#!/usr/bin/env python3
"""Instala o Cordel e inicializa ou verifica projetos consumidores."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


CORDEL_VERSION = "0.4.0"
SCHEMA_VERSION = 4
CONFIG_DIR = ".cordel"
CONFIG_FILE = "project.json"
SOURCE_KEYS = (
    "requirements",
    "asis",
    "decisions",
    "needs",
    "stories",
    "specs",
    "analyses",
    "evidence",
)
AGENT_FILES = {
    "codex": ("AGENTS.md", "agents.md"),
    "claude": ("CLAUDE.md", "claude.md"),
}
MANAGED_BLOCK_START = "<!-- cordel:start -->"
MANAGED_BLOCK_END = "<!-- cordel:end -->"

# Vocabulário canônico: fonte documental em method/vocabulary.md (ADR-001).
GATES = ("BLOCKED", "READY_TO_SPECIFY", "READY_TO_IMPLEMENT")
ARTIFACT_TYPES = ("requirements", "needs", "stories", "specs", "decisions", "analyses")
ARTIFACT_STATUSES = {
    "needs": ("open", "accepted", "rejected", "superseded"),
    "stories": ("draft", "ready", "in-progress", "done", "cancelled", "superseded"),
    "specs": ("draft", "approved", "superseded"),
    "decisions": ("proposed", "accepted", "rejected", "superseded"),
    "analyses": ("active", "closed", "superseded"),
}
STORY_STATUSES_REQUIRING_READY_GATE = ("ready", "in-progress", "done")
APPROVAL_KEYS = ("scope", "ready", "verified")
DEFAULT_ROLES = ("product", "dev", "qa", "infra")
DEFAULT_APPROVALS = {"scope": "product", "ready": "dev", "verified": "qa"}

REQUIRED_FRONTMATTER = ("id", "title", "status", "owners", "updated")
REFERENCE_FIELDS = (
    "supersedes",
    "story",
    "stories",
    "needs",
    "requirements",
    "specs",
    "decisions",
)
NON_ARTIFACT_FILES = ("README.md", "index.md")
LANGUAGE_TAG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
LEGACY_TEMPLATES = ("necessidade.md", "analise.md")

# Integração gitflow (ADR-002): tipos de branch e direções de merge permitidas.
DEFAULT_INTEGRATION = {"production_branch": "main", "integration_branch": "develop"}
WORK_BRANCH_TYPES = ("feature", "hotfix")
ALLOWED_MERGES = {
    "feature": ("integration",),
    "release": ("production", "integration"),
    "hotfix": ("production", "integration"),
    "production": ("integration",),
}
RELEASE_VERSION = re.compile(r"^v?\d+(\.\d+)*$")
WORK_BRANCH_REST = re.compile(r"^([A-Za-z0-9]+)(?:-([a-z0-9]+(?:-[a-z0-9]+)*))?$")
PR_TEMPLATE_PATH = Path(".github") / "pull_request_template.md"


def default_config(project_name: str) -> Dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "cordel_version": CORDEL_VERSION,
        "project": {
            "name": project_name,
            "docs_language": "pt-BR",
            "language": "",
            "repositories": [],
        },
        "roles": {role: [] for role in DEFAULT_ROLES},
        "sources": {
            "requirements": source(".cordel/product/requirements", "product-owner"),
            "asis": source(".cordel/product/context", "service-team"),
            "decisions": source(".cordel/product/decisions", "service-team"),
            "needs": source(".cordel/work/needs", "product-owner"),
            "stories": source(".cordel/work/stories", "service-team"),
            "specs": source(".cordel/work/specs", "service-team"),
            "analyses": source(".cordel/work/analyses", "service-team"),
            "evidence": source(".cordel/evidence", "service-team"),
        },
        "storage": {
            "archive": ".cordel/archive",
            "generated": ".cordel/generated",
            "local": ".cordel/local",
        },
        "identifiers": {
            "requirements": ["REQ-", "NFR-"],
            "needs": "NEED-",
            "stories": "STORY-",
            "specs": "SPEC-",
            "decisions": "ADR-",
            "analyses": "ANALYSIS-",
        },
        "commands": {"reconcile": "", "build": "", "test": ""},
        "integration": dict(DEFAULT_INTEGRATION),
        "policies": {
            "new_scope_requires_owner_decision": True,
            "ready_requires_gate": True,
            "technical_claims_require_evidence": True,
            "evidence_format": "path:line",
            "approvals": dict(DEFAULT_APPROVALS),
        },
    }


def source(location: str, owner: str) -> Dict[str, str]:
    return {"kind": "path", "location": location, "owner": owner}


def write_json(path: Path, value: Dict[str, Any]) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def ensure_inside(root: Path, candidate: Path) -> Path:
    resolved_root = root.resolve()
    resolved = candidate.resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(
            f"caminho fora da raiz Cordel corrente: {candidate}; "
            "referências a diretórios ancestrais não são permitidas"
        ) from exc
    return resolved


def update_managed_block(path: Path, block: str) -> str:
    block = block.strip() + "\n"
    if MANAGED_BLOCK_START not in block or MANAGED_BLOCK_END not in block:
        raise ValueError(f"bloco Cordel inválido: {path.name}")

    if not path.exists():
        path.write_text(block, encoding="utf-8")
        return "created"

    current = path.read_text(encoding="utf-8")
    start_count = current.count(MANAGED_BLOCK_START)
    end_count = current.count(MANAGED_BLOCK_END)
    if start_count == 0 and end_count == 0:
        separator = "" if not current.strip() else "\n\n"
        path.write_text(current.rstrip() + separator + block, encoding="utf-8")
        return "updated"
    if start_count != 1 or end_count != 1:
        raise ValueError(
            f"marcadores Cordel inconsistentes em {path}; corrija-os antes de executar init"
        )

    start = current.index(MANAGED_BLOCK_START)
    end_marker = current.find(MANAGED_BLOCK_END)
    if end_marker < start:
        raise ValueError(
            f"marcadores Cordel fora de ordem em {path}; corrija-os antes de executar init"
        )
    end = end_marker + len(MANAGED_BLOCK_END)
    replacement = block.rstrip()
    updated = current[:start] + replacement + current[end:]
    if updated == current:
        return "unchanged"
    path.write_text(updated, encoding="utf-8")
    return "updated"


def init_project(
    root: Path, agents: Sequence[str] = ("codex", "claude"), github: bool = False
) -> int:
    invalid_agents = [agent for agent in agents if agent not in AGENT_FILES]
    if invalid_agents:
        raise ValueError(
            "agente(s) não suportado(s): " + ", ".join(invalid_agents)
        )

    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    config_dir = root / CONFIG_DIR
    config_dir.mkdir(exist_ok=True)
    config_path = config_dir / CONFIG_FILE
    created: List[Path] = []
    updated: List[Path] = []

    if not config_path.exists():
        write_json(config_path, default_config(root.name))
        created.append(config_path)

    config = load_config(config_path)
    sources = config.get("sources", {})
    for key in SOURCE_KEYS:
        value = sources.get(key, {})
        if not isinstance(value, dict) or value.get("kind") != "path":
            continue
        location = value.get("location")
        if not isinstance(location, str) or not location.strip():
            continue
        target = ensure_inside(root, root / location)
        if not target.exists():
            target.mkdir(parents=True)
            created.append(target)

    storage = config.get("storage", {})
    if isinstance(storage, dict):
        for value in storage.values():
            if not isinstance(value, str) or not value.strip():
                continue
            target = ensure_inside(root, root / value)
            if not target.exists():
                target.mkdir(parents=True)
                created.append(target)

    index_path = config_dir / "index.md"
    if not index_path.exists():
        index_path.write_text(index_content(root.name), encoding="utf-8")
        created.append(index_path)

    ignore_path = config_dir / ".gitignore"
    if not ignore_path.exists():
        ignore_path.write_text("generated/\nlocal/\n", encoding="utf-8")
        created.append(ignore_path)

    template_source = Path(__file__).resolve().parents[1] / "assets" / "templates"
    template_target = config_dir / "templates"
    template_target.mkdir(exist_ok=True)
    for source in sorted(template_source.glob("*.md")):
        target = template_target / source.name
        if not target.exists():
            shutil.copy2(source, target)
            created.append(target)

    if github:
        pr_template = ensure_inside(root, root / PR_TEMPLATE_PATH)
        if not pr_template.exists():
            pr_template.parent.mkdir(exist_ok=True)
            shutil.copy2(
                Path(__file__).resolve().parents[1] / "assets" / "github" / PR_TEMPLATE_PATH.name,
                pr_template,
            )
            created.append(pr_template)

    instruction_source = Path(__file__).resolve().parents[1] / "assets" / "instructions"
    for agent in agents:
        target_name, source_name = AGENT_FILES[agent]
        target = root / target_name
        block = (instruction_source / source_name).read_text(encoding="utf-8")
        result = update_managed_block(target, block)
        if result == "created":
            created.append(target)
        elif result == "updated":
            updated.append(target)

    if created:
        print("Criados:")
        for path in created:
            print(f"  - {path.relative_to(root)}")
    if updated:
        print("Atualizados:")
        for path in updated:
            print(f"  - {path.relative_to(root)}")
    if not created and not updated:
        print("Nenhum arquivo alterado; a estrutura já existia.")
    print(f"Configuração: {config_path}")
    return 0


def install_skill(destination: Optional[Path] = None) -> int:
    source_dir = Path(__file__).resolve().parents[1]
    skills_dir = destination
    if skills_dir is None:
        codex_home = os.environ.get("CODEX_HOME")
        skills_dir = (
            Path(codex_home) / "skills"
            if codex_home
            else Path.home() / ".codex" / "skills"
        )

    skills_dir = skills_dir.expanduser().resolve()
    target_dir = skills_dir / source_dir.name
    if target_dir == source_dir:
        print(f"Nenhum arquivo alterado; a skill já está instalada em {target_dir}")
        return 0
    try:
        target_dir.relative_to(source_dir)
    except ValueError:
        pass
    else:
        raise ValueError(
            f"destino não pode ficar dentro da origem da skill: {target_dir}"
        )
    if target_dir.exists():
        raise ValueError(
            f"destino já existe: {target_dir}. Remova ou renomeie a instalação "
            "existente antes de atualizar."
        )

    skills_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_dir, target_dir)
    print(f"Skill instalada em: {target_dir}")
    return 0


def load_config(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"configuração não encontrada: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido em {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("a raiz da configuração deve ser um objeto JSON")
    return value


def index_content(project_name: str) -> str:
    return f"""# Contexto de {project_name}

Este índice aponta para conhecimento ativo e canônico. Não replique o conteúdo dos
artefatos aqui; mantenha links, responsáveis e uma descrição curta.

## Contexto canônico

- Requisitos:
- AS-IS:
- Decisões vigentes:

## Trabalho ativo

- Necessidades:
- Stories e specs:
- Análises:

## Fontes externas

- Sistema, responsável e endereço:
"""


def require_object(config: Dict[str, Any], key: str, errors: List[str]) -> Dict[str, Any]:
    value = config.get(key)
    if not isinstance(value, dict):
        errors.append(f"campo obrigatório '{key}' deve ser um objeto")
        return {}
    return value


def check_project(root: Path) -> int:
    root = root.resolve()
    config_path = root / CONFIG_DIR / CONFIG_FILE
    errors: List[str] = []
    warnings: List[str] = []
    try:
        config = load_config(config_path)
    except ValueError as exc:
        print(f"ERRO: {exc}")
        return 1

    if config.get("schema_version") == 3:
        print(
            "ERRO: configuração no schema v3; execute "
            f"'cordel.py migrate {root}' para converter ao schema v{SCHEMA_VERSION}"
        )
        print("NO-GO: 1 erro(s), 0 aviso(s)")
        return 1
    if config.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version deve ser {SCHEMA_VERSION}")
    if not isinstance(config.get("cordel_version"), str) or not config.get(
        "cordel_version", ""
    ).strip():
        errors.append("cordel_version deve ser preenchido")

    project = require_object(config, "project", errors)
    if not isinstance(project.get("name"), str) or not project.get("name", "").strip():
        errors.append("project.name deve ser preenchido")
    docs_language = project.get("docs_language")
    if not isinstance(docs_language, str) or not LANGUAGE_TAG.match(docs_language):
        errors.append(
            "project.docs_language deve ser uma tag de idioma BCP 47, como 'pt-BR', 'en' ou 'es'"
        )
    repositories = project.get("repositories")
    if not isinstance(repositories, list):
        errors.append("project.repositories deve ser uma lista")
    elif not repositories:
        warnings.append("project.repositories está vazio")
    else:
        for index, repository in enumerate(repositories):
            if not isinstance(repository, str) or not repository.strip():
                errors.append(
                    f"project.repositories[{index}] deve ser um caminho relativo não vazio"
                )
                continue
            repository_path = Path(repository)
            if repository_path.is_absolute():
                errors.append(
                    f"project.repositories[{index}] deve ser relativo à raiz do projeto"
                )
                continue
            try:
                resolved = ensure_inside(root, root / repository_path)
            except ValueError as exc:
                errors.append(f"project.repositories[{index}]: {exc}")
                continue
            if not resolved.is_dir():
                errors.append(f"repositório não existe: {repository}")

    roles = require_object(config, "roles", errors)
    for role, members in roles.items():
        if not role.strip():
            errors.append("roles não pode conter papel com nome vazio")
        elif not isinstance(members, list) or not all(
            isinstance(member, str) and member.strip() for member in members
        ):
            errors.append(f"roles.{role} deve ser uma lista de responsáveis não vazios")
        elif not members:
            warnings.append(f"roles.{role} ainda não tem responsáveis")

    sources = require_object(config, "sources", errors)
    for key in SOURCE_KEYS:
        value = sources.get(key)
        if not isinstance(value, dict):
            errors.append(f"sources.{key} deve ser um objeto")
            continue
        kind = value.get("kind")
        location = value.get("location")
        owner = value.get("owner")
        if kind not in ("path", "url"):
            errors.append(f"sources.{key}.kind deve ser 'path' ou 'url'")
            continue
        if not isinstance(location, str) or not location.strip():
            errors.append(f"sources.{key}.location deve ser preenchido")
            continue
        if not isinstance(owner, str) or not owner.strip():
            errors.append(f"sources.{key}.owner deve ser preenchido")
        if kind == "url":
            if not location.startswith(("https://", "http://")):
                errors.append(f"sources.{key}.location deve ser uma URL HTTP(S)")
            continue
        source_path = Path(location)
        if source_path.is_absolute():
            errors.append(f"sources.{key}.location deve ser relativo à raiz do projeto")
            continue
        try:
            resolved = ensure_inside(root, root / source_path)
        except ValueError as exc:
            errors.append(f"sources.{key}: {exc}")
            continue
        if not resolved.is_dir():
            errors.append(f"sources.{key} não existe: {location}")

    storage = require_object(config, "storage", errors)
    for key in ("archive", "generated", "local"):
        value = storage.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"storage.{key} deve ser um caminho relativo não vazio")
            continue
        path = Path(value)
        if path.is_absolute():
            errors.append(f"storage.{key} deve ser relativo à raiz do projeto")
            continue
        try:
            resolved = ensure_inside(root, root / path)
        except ValueError as exc:
            errors.append(f"storage.{key}: {exc}")
            continue
        if not resolved.is_dir():
            errors.append(f"storage.{key} não existe: {value}")

    identifiers = require_object(config, "identifiers", errors)
    for key in ARTIFACT_TYPES:
        value = identifiers.get(key)
        if isinstance(value, str):
            valid = bool(value.strip())
        elif isinstance(value, list):
            valid = bool(value) and all(isinstance(item, str) and item for item in value)
        else:
            valid = False
        if not valid:
            errors.append(f"identifiers.{key} deve conter prefixo(s) não vazio(s)")

    commands = require_object(config, "commands", errors)
    for key in ("reconcile", "build", "test"):
        value = commands.get(key)
        if not isinstance(value, str):
            errors.append(f"commands.{key} deve ser texto")
        elif not value.strip():
            warnings.append(f"commands.{key} ainda não foi configurado")

    integration = require_object(config, "integration", errors)
    branch_names = []
    for key in DEFAULT_INTEGRATION:
        value = integration.get(key)
        if not isinstance(value, str) or not value.strip() or any(c.isspace() for c in value):
            errors.append(f"integration.{key} deve ser um nome de branch sem espaços")
        else:
            branch_names.append(value)
    if len(branch_names) == 2 and branch_names[0] == branch_names[1]:
        errors.append("integration.production_branch e integration_branch devem ser diferentes")

    policies = require_object(config, "policies", errors)
    for key in (
        "new_scope_requires_owner_decision",
        "ready_requires_gate",
        "technical_claims_require_evidence",
    ):
        if not isinstance(policies.get(key), bool):
            errors.append(f"policies.{key} deve ser booleano")
    if not isinstance(policies.get("evidence_format"), str) or not policies.get(
        "evidence_format", ""
    ).strip():
        errors.append("policies.evidence_format deve ser preenchido")
    approvals = policies.get("approvals")
    if not isinstance(approvals, dict):
        errors.append("policies.approvals deve ser um objeto")
    else:
        for key in APPROVAL_KEYS:
            value = approvals.get(key)
            approvers = [value] if isinstance(value, str) else value
            if not isinstance(approvers, list) or not approvers or not all(
                isinstance(role, str) and role.strip() for role in approvers
            ):
                errors.append(f"policies.approvals.{key} deve indicar papel(is) de roles")
                continue
            for role in approvers:
                if role not in roles:
                    errors.append(
                        f"policies.approvals.{key} referencia papel inexistente: {role}"
                    )

    artifact_count = 0
    if not errors:
        artifact_count = check_artifacts(root, config, errors, warnings)

    for warning in warnings:
        print(f"AVISO: {warning}")
    for error in errors:
        print(f"ERRO: {error}")
    if errors:
        print(f"NO-GO: {len(errors)} erro(s), {len(warnings)} aviso(s)")
        return 1
    print(
        f"GO: configuração válida, {artifact_count} artefato(s) válido(s), "
        f"{len(warnings)} aviso(s)"
    )
    return 0


def parse_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> Optional[Dict[str, Any]]:
    """Lê o subconjunto de YAML usado pelos templates: escalares e listas simples."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError("frontmatter sem delimitador de fechamento '---'")

    data: Dict[str, Any] = {}
    list_key: Optional[str] = None
    for number, raw in enumerate(lines[1:end], start=2):
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("-") and list_key is not None:
            data[list_key].append(parse_scalar(stripped[1:]))
            continue
        key, separator, value = line.partition(":")
        if not separator or line[0].isspace() or not key.strip():
            raise ValueError(f"linha {number} do frontmatter não reconhecida")
        key = key.strip()
        value = value.strip()
        list_key = None
        if not value:
            data[key] = []
            list_key = key
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [parse_scalar(item) for item in inner.split(",")] if inner else []
        else:
            data[key] = parse_scalar(value)
    return data


def artifact_prefixes(identifiers: Dict[str, Any]) -> List[Tuple[str, str]]:
    prefixes: List[Tuple[str, str]] = []
    for artifact_type in ARTIFACT_TYPES:
        value = identifiers[artifact_type]
        for prefix in [value] if isinstance(value, str) else value:
            prefixes.append((prefix, artifact_type))
    return sorted(prefixes, key=lambda item: len(item[0]), reverse=True)


def artifact_type_of(identifier: str, prefixes: List[Tuple[str, str]]) -> Optional[str]:
    for prefix, artifact_type in prefixes:
        if identifier.startswith(prefix) and len(identifier) > len(prefix):
            return artifact_type
    return None


def as_list(value: Any) -> List[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def check_artifacts(
    root: Path, config: Dict[str, Any], errors: List[str], warnings: List[str]
) -> int:
    """Valida frontmatter, identificadores, status, gates e vínculos dos artefatos locais."""
    sources = config["sources"]
    prefixes = artifact_prefixes(config["identifiers"])
    directories = [
        root / sources[artifact_type]["location"]
        for artifact_type in ARTIFACT_TYPES
        if sources[artifact_type]["kind"] == "path"
    ]
    directories.append(root / config["storage"]["archive"])
    files = sorted(
        {
            path.resolve()
            for directory in directories
            for path in directory.rglob("*.md")
            if path.is_file() and path.name not in NON_ARTIFACT_FILES
        }
    )

    registry: Dict[str, str] = {}
    artifacts: List[Tuple[str, Dict[str, Any]]] = []
    for path in files:
        try:
            relative = ensure_inside(root, path).relative_to(root).as_posix()
        except ValueError as exc:
            errors.append(str(exc))
            continue
        try:
            data = parse_frontmatter(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            errors.append(f"{relative}: {exc}")
            continue
        if data is None:
            warnings.append(f"{relative}: sem frontmatter; o arquivo não é rastreável")
            continue

        identifier = data.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"{relative}: campo 'id' ausente ou vazio")
            continue
        artifact_type = artifact_type_of(identifier, prefixes)
        if artifact_type is None:
            errors.append(
                f"{relative}: id {identifier} não usa prefixo configurado em identifiers"
            )
            continue
        if identifier in registry:
            errors.append(
                f"id duplicado {identifier}: {registry[identifier]} e {relative}"
            )
            continue
        registry[identifier] = relative
        artifacts.append((relative, data))
        if artifact_type == "requirements":
            continue

        missing = [field for field in REQUIRED_FRONTMATTER if field not in data]
        if missing:
            errors.append(f"{relative}: campos obrigatórios ausentes: {', '.join(missing)}")
        status = data.get("status")
        valid_statuses = ARTIFACT_STATUSES[artifact_type]
        if "status" in data and status not in valid_statuses:
            errors.append(
                f"{relative}: status {status!r} inválido para {artifact_type}; "
                f"use {', '.join(valid_statuses)}"
            )
        owners = data.get("owners")
        if "owners" in data and not isinstance(owners, list):
            errors.append(f"{relative}: owners deve ser uma lista")
        elif owners == []:
            warnings.append(f"{relative}: owners está vazio")
        if "updated" in data:
            try:
                datetime.date.fromisoformat(str(data["updated"]))
            except ValueError:
                errors.append(f"{relative}: updated deve ser uma data AAAA-MM-DD")

        if artifact_type == "stories":
            gate = data.get("gate")
            if gate is None:
                errors.append(f"{relative}: story sem campo gate")
            elif gate not in GATES:
                errors.append(
                    f"{relative}: gate {gate!r} inválido; use {', '.join(GATES)}"
                )
            elif status in STORY_STATUSES_REQUIRING_READY_GATE and gate != "READY_TO_IMPLEMENT":
                errors.append(
                    f"{relative}: status {status} exige gate READY_TO_IMPLEMENT"
                )

    for relative, data in artifacts:
        for field in REFERENCE_FIELDS:
            for reference in as_list(data.get(field)):
                if not isinstance(reference, str) or not reference.strip():
                    continue
                reference_type = artifact_type_of(reference, prefixes)
                if reference_type is None:
                    warnings.append(
                        f"{relative}: {field} referencia {reference} com prefixo "
                        "desconhecido; vínculo não verificado"
                    )
                elif sources[reference_type]["kind"] == "url":
                    continue
                elif reference not in registry:
                    message = f"{relative}: {field} referencia {reference}, que não existe"
                    if reference_type == "requirements":
                        warnings.append(message)
                    else:
                        errors.append(message)
    return len(registry)


def classify_branch(
    branch: str, integration: Dict[str, str], story_prefixes: Sequence[str]
) -> Optional[str]:
    """Retorna o tipo gitflow do branch ou None quando o nome não segue a convenção."""
    if branch == integration["production_branch"]:
        return "production"
    if branch == integration["integration_branch"]:
        return "integration"
    branch_type, separator, rest = branch.partition("/")
    if not separator:
        return None
    if branch_type == "release":
        return "release" if RELEASE_VERSION.match(rest) else None
    if branch_type in WORK_BRANCH_TYPES:
        for prefix in sorted(story_prefixes, key=len, reverse=True):
            if rest.startswith(prefix) and WORK_BRANCH_REST.match(rest[len(prefix):]):
                return branch_type
    return None


def check_branch(root: Path, branch: str, base: Optional[str] = None) -> int:
    root = root.resolve()
    config = load_config(root / CONFIG_DIR / CONFIG_FILE)
    integration = config.get("integration")
    identifiers = config.get("identifiers")
    if not isinstance(integration, dict) or not isinstance(identifiers, dict):
        raise ValueError("integration e identifiers devem estar configurados; execute check")
    stories = identifiers.get("stories")
    story_prefixes = [stories] if isinstance(stories, str) else list(stories or [])
    production = integration.get("production_branch")
    develop = integration.get("integration_branch")
    if not isinstance(production, str) or not isinstance(develop, str) or not story_prefixes:
        raise ValueError(
            "integration.production_branch, integration.integration_branch e "
            "identifiers.stories devem estar configurados; execute check"
        )

    example = story_prefixes[0]
    errors: List[str] = []
    branch_type = classify_branch(branch, integration, story_prefixes)
    if branch_type is None:
        errors.append(
            f"branch '{branch}' não segue o gitflow; use feature/{example}123-slug, "
            f"hotfix/{example}123-slug ou release/X.Y.Z"
        )
    elif base is not None:
        bases = {production: "production", develop: "integration"}
        allowed = ALLOWED_MERGES.get(branch_type, ())
        if bases.get(base) not in allowed:
            targets = [name for name, kind in bases.items() if kind in allowed]
            errors.append(
                f"merge de '{branch}' em '{base}' não é permitido; destino(s) válido(s): "
                + (", ".join(targets) if targets else f"nenhum (use release/ para chegar a {production})")
            )

    for error in errors:
        print(f"ERRO: {error}")
    if errors:
        print(f"NO-GO: {len(errors)} erro(s)")
        return 1
    target = f" -> {base}" if base is not None else ""
    print(f"GO: branch {branch} ({branch_type}){target}")
    return 0


def migrate_project(root: Path) -> int:
    root = root.resolve()
    config_path = root / CONFIG_DIR / CONFIG_FILE
    config = load_config(config_path)
    version = config.get("schema_version")
    if version == SCHEMA_VERSION:
        print(
            f"Nenhum arquivo alterado; a configuração já está no schema v{SCHEMA_VERSION}."
        )
        return 0
    if version != 3:
        raise ValueError(
            f"migração suportada apenas a partir do schema v3; encontrado: {version!r}"
        )
    project = config.get("project")
    policies = config.get("policies")
    if not isinstance(project, dict) or not isinstance(policies, dict):
        raise ValueError("project e policies devem ser objetos antes da migração")

    project.setdefault("docs_language", "pt-BR")
    policies.setdefault("approvals", dict(DEFAULT_APPROVALS))
    migrated: Dict[str, Any] = {}
    for key, value in config.items():
        if key == "policies" and "integration" not in config:
            migrated["integration"] = dict(DEFAULT_INTEGRATION)
        migrated[key] = value
        if key == "project" and "roles" not in config:
            migrated["roles"] = {role: [] for role in DEFAULT_ROLES}
    migrated["schema_version"] = SCHEMA_VERSION
    migrated["cordel_version"] = CORDEL_VERSION
    write_json(config_path, migrated)

    print(f"Configuração migrada para o schema v{SCHEMA_VERSION}: {config_path}")
    print("Revise project.docs_language, roles, integration e policies.approvals.")
    print("Stories existentes precisam do campo 'gate' no frontmatter (BLOCKED,")
    print("READY_TO_SPECIFY ou READY_TO_IMPLEMENT); use 'check' para localizá-las.")
    legacy = [
        name
        for name in LEGACY_TEMPLATES
        if (root / CONFIG_DIR / "templates" / name).exists()
    ]
    if legacy:
        print(
            "Templates antigos ainda presentes em .cordel/templates: "
            + ", ".join(legacy)
            + ". Execute 'init' para copiar need.md e analysis.md e remova os antigos."
        )
    return 0


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Instala o Cordel e inicializa ou verifica projetos consumidores."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    install = subparsers.add_parser(
        "install", help="instala a skill no diretório de skills do Codex"
    )
    install.add_argument(
        "destination",
        nargs="?",
        type=Path,
        help="diretório de skills (padrão: CODEX_HOME/skills ou ~/.codex/skills)",
    )
    init = subparsers.add_parser("init")
    init.add_argument("project", type=Path, help="raiz do projeto")
    agents = init.add_mutually_exclusive_group()
    agents.add_argument(
        "--codex", dest="agents", action="store_const", const=("codex",),
        help="integra somente AGENTS.md",
    )
    agents.add_argument(
        "--claude", dest="agents", action="store_const", const=("claude",),
        help="integra somente CLAUDE.md",
    )
    agents.add_argument(
        "--all", dest="agents", action="store_const", const=("codex", "claude"),
        help="integra AGENTS.md e CLAUDE.md (padrão)",
    )
    agents.add_argument(
        "--no-agent-files", dest="agents", action="store_const", const=(),
        help="não cria nem atualiza arquivos de orientação de agentes",
    )
    init.set_defaults(agents=("codex", "claude"))
    init.add_argument(
        "--github", action="store_true",
        help=f"cria {PR_TEMPLATE_PATH.as_posix()} quando ainda não existir",
    )

    check = subparsers.add_parser(
        "check", help="valida a configuração e os artefatos do projeto"
    )
    check.add_argument("project", type=Path, help="raiz do projeto")
    branch = subparsers.add_parser(
        "check-branch", help="valida o nome do branch e o destino do merge no gitflow"
    )
    branch.add_argument("project", type=Path, help="raiz do projeto")
    branch.add_argument("branch", help="nome do branch de origem")
    branch.add_argument("--base", help="branch de destino do pull request")
    migrate = subparsers.add_parser(
        "migrate", help=f"converte a configuração do schema v3 para o v{SCHEMA_VERSION}"
    )
    migrate.add_argument("project", type=Path, help="raiz do projeto")
    return parser.parse_args(list(argv))


def main(argv: Iterable[str] = sys.argv[1:]) -> int:
    args = parse_args(argv)
    try:
        if args.command == "install":
            return install_skill(args.destination)
        if args.command == "init":
            return init_project(args.project, args.agents, args.github)
        if args.command == "check-branch":
            return check_branch(args.project, args.branch, args.base)
        if args.command == "migrate":
            return migrate_project(args.project)
        return check_project(args.project)
    except ValueError as exc:
        print(f"ERRO: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
