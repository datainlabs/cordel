from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPOSITORY_ROOT / "skill" / "cordel" / "scripts" / "cordel.py"
SPEC = importlib.util.spec_from_file_location("cordel", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"não foi possível carregar o módulo Cordel em {SCRIPT_PATH}")
cordel = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cordel)


def artifact(identifier: str, status: str, **fields: str) -> str:
    lines = [
        "---",
        f"id: {identifier}",
        'title: "Título"',
        f"status: {status}",
        "owners: [service-team]",
        "updated: 2026-12-16",
    ]
    lines += [f"{key}: {value}" for key, value in fields.items()]
    return "\n".join(lines + ["---", "", "# Conteúdo", ""])


class CordelArtifactValidationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name) / "orders"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cordel.init_project(self.root, agents=()), 0)
        self.config_path = self.root / ".cordel" / "project.json"
        config = cordel.load_config(self.config_path)
        config["project"]["repositories"] = ["."]
        cordel.write_json(self.config_path, config)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write(self, relative: str, content: str) -> None:
        path = self.root / ".cordel" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def check(self) -> tuple[int, str]:
        output = io.StringIO()
        with redirect_stdout(output):
            result = cordel.check_project(self.root)
        return result, output.getvalue()

    def test_linked_artifacts_are_valid(self) -> None:
        self.write("work/needs/NEED-001.md", artifact("NEED-001", "accepted"))
        self.write(
            "work/stories/STORY-001.md",
            artifact(
                "STORY-001", "ready", gate="READY_TO_IMPLEMENT", needs="[NEED-001]"
            ),
        )
        self.write("work/specs/SPEC-001.md", artifact("SPEC-001", "approved", story="STORY-001"))
        self.write("archive/ADR-001.md", artifact("ADR-001", "superseded"))
        self.write(
            "product/decisions/ADR-002.md",
            artifact("ADR-002", "accepted", supersedes="\n  - ADR-001"),
        )

        result, output = self.check()

        self.assertEqual(result, 0, output)
        self.assertIn("5 artefato(s) válido(s)", output)

    def test_duplicate_identifier_is_rejected(self) -> None:
        self.write("work/stories/STORY-001.md", artifact("STORY-001", "draft", gate="BLOCKED"))
        self.write("archive/STORY-001-old.md", artifact("STORY-001", "cancelled", gate="BLOCKED"))

        result, output = self.check()

        self.assertEqual(result, 1)
        self.assertIn("id duplicado STORY-001", output)

    def test_story_requires_valid_gate_consistent_with_status(self) -> None:
        self.write("work/stories/STORY-001.md", artifact("STORY-001", "draft"))
        self.write("work/stories/STORY-002.md", artifact("STORY-002", "draft", gate="PRONTO"))
        self.write("work/stories/STORY-003.md", artifact("STORY-003", "done", gate="BLOCKED"))

        result, output = self.check()

        self.assertEqual(result, 1)
        self.assertIn("STORY-001.md: story sem campo gate", output)
        self.assertIn("STORY-002.md: gate 'PRONTO' inválido", output)
        self.assertIn("STORY-003.md: status done exige gate READY_TO_IMPLEMENT", output)

    def test_invalid_status_date_and_prefix_are_rejected(self) -> None:
        self.write("work/specs/SPEC-001.md", artifact("SPEC-001", "aprovada"))
        self.write(
            "work/analyses/ANALYSIS-1.md",
            artifact("ANALYSIS-1", "active").replace("2026-12-16", "16/12/2026"),
        )
        self.write("work/needs/TASK-1.md", artifact("TASK-1", "open"))

        result, output = self.check()

        self.assertEqual(result, 1)
        self.assertIn("status 'aprovada' inválido para specs", output)
        self.assertIn("updated deve ser uma data AAAA-MM-DD", output)
        self.assertIn("id TASK-1 não usa prefixo configurado", output)

    def test_orphan_references_follow_source_authority(self) -> None:
        config = cordel.load_config(self.config_path)
        config["sources"]["needs"] = {
            "kind": "url",
            "location": "https://tracker.example.com/project",
            "owner": "product-team",
        }
        cordel.write_json(self.config_path, config)
        self.write(
            "work/stories/STORY-001.md",
            artifact(
                "STORY-001",
                "draft",
                gate="BLOCKED",
                needs="[NEED-404]",
                requirements="[REQ-404]",
            ),
        )
        self.write("work/specs/SPEC-001.md", artifact("SPEC-001", "draft", story="STORY-404"))

        result, output = self.check()

        self.assertEqual(result, 1)
        self.assertNotIn("NEED-404", output)
        self.assertIn("AVISO: .cordel/work/stories/STORY-001.md: requirements referencia REQ-404", output)
        self.assertIn("ERRO: .cordel/work/specs/SPEC-001.md: story referencia STORY-404", output)

    def test_file_without_frontmatter_only_warns(self) -> None:
        self.write("work/analyses/notas.md", "# Notas soltas\n")

        result, output = self.check()

        self.assertEqual(result, 0, output)
        self.assertIn("notas.md: sem frontmatter", output)

    def test_roles_referenced_by_approvals_must_exist(self) -> None:
        config = cordel.load_config(self.config_path)
        config["policies"]["approvals"]["verified"] = ["qa", "security"]
        cordel.write_json(self.config_path, config)

        result, output = self.check()

        self.assertEqual(result, 1)
        self.assertIn("policies.approvals.verified referencia papel inexistente: security", output)

    def test_v3_configuration_is_migrated(self) -> None:
        config = cordel.load_config(self.config_path)
        config["schema_version"] = 3
        config["cordel_version"] = "0.3.0"
        del config["roles"]
        del config["project"]["docs_language"]
        del config["policies"]["approvals"]
        del config["integration"]
        cordel.write_json(self.config_path, config)

        result, output = self.check()
        self.assertEqual(result, 1)
        self.assertIn("migrate", output)

        with redirect_stdout(io.StringIO()):
            self.assertEqual(cordel.migrate_project(self.root), 0)
        migrated = cordel.load_config(self.config_path)
        self.assertEqual(migrated["schema_version"], cordel.SCHEMA_VERSION)
        self.assertEqual(migrated["project"]["docs_language"], "pt-BR")
        self.assertEqual(migrated["integration"], cordel.DEFAULT_INTEGRATION)
        self.assertEqual(list(migrated)[:4], ["schema_version", "cordel_version", "project", "roles"])
        result, output = self.check()
        self.assertEqual(result, 0, output)

        second = io.StringIO()
        with redirect_stdout(second):
            self.assertEqual(cordel.migrate_project(self.root), 0)
        self.assertIn("Nenhum arquivo alterado", second.getvalue())

    def test_example_configuration_is_valid(self) -> None:
        example = json.loads((REPOSITORY_ROOT / "example" / "project.json").read_text())
        for repository in example["project"]["repositories"]:
            (self.root / repository).mkdir()
        cordel.write_json(self.config_path, example)

        result, output = self.check()

        self.assertEqual(result, 0, output)


class CordelVocabularyConsistencyTest(unittest.TestCase):
    def test_canonical_terms_are_documented(self) -> None:
        terms = set(cordel.GATES)
        for statuses in cordel.ARTIFACT_STATUSES.values():
            terms.update(statuses)
        terms.update(cordel.APPROVAL_KEYS)
        documents = [
            REPOSITORY_ROOT / "method" / "vocabulary.md",
            REPOSITORY_ROOT / "skill" / "cordel" / "SKILL.md",
        ]
        for document in documents:
            text = document.read_text(encoding="utf-8")
            missing = sorted(term for term in terms if f"`{term}`" not in text)
            self.assertEqual(missing, [], f"{document.name} não documenta: {missing}")


if __name__ == "__main__":
    unittest.main()
