from __future__ import annotations

import importlib.util
import io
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


class CordelIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name) / "orders"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cordel.init_project(self.root, agents=()), 0)
        self.config_path = self.root / ".cordel" / "project.json"

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def check_branch(self, branch: str, base: str | None = None) -> tuple[int, str]:
        output = io.StringIO()
        with redirect_stdout(output):
            result = cordel.check_branch(self.root, branch, base)
        return result, output.getvalue()

    def test_gitflow_branches_and_targets_are_accepted(self) -> None:
        cases = [
            ("feature/STORY-042-aviso-aprovacao", "develop"),
            ("feature/STORY-042", "develop"),
            ("hotfix/STORY-051-corrige-calculo", "main"),
            ("hotfix/STORY-051", "develop"),
            ("release/1.4.0", "main"),
            ("release/v2.0", "develop"),
            ("main", "develop"),
        ]
        for branch, base in cases:
            with self.subTest(branch=branch, base=base):
                result, output = self.check_branch(branch, base)
                self.assertEqual(result, 0, output)

    def test_branch_names_outside_convention_are_rejected(self) -> None:
        for branch in (
            "feature/aviso-aprovacao",
            "feature/STORY-",
            "feature/STORY-042-Aviso",
            "feat/STORY-042",
            "bugfix/STORY-042",
            "release/proxima",
            "STORY-042",
        ):
            with self.subTest(branch=branch):
                result, output = self.check_branch(branch)
                self.assertEqual(result, 1)
                self.assertIn("não segue o gitflow", output)

    def test_merge_targets_follow_gitflow(self) -> None:
        for branch, base in (
            ("feature/STORY-042", "main"),
            ("develop", "main"),
            ("release/1.4.0", "staging"),
        ):
            with self.subTest(branch=branch, base=base):
                result, output = self.check_branch(branch, base)
                self.assertEqual(result, 1)
                self.assertIn("não é permitido", output)

    def test_tracker_prefixes_and_custom_branch_names_are_respected(self) -> None:
        config = cordel.load_config(self.config_path)
        config["identifiers"]["stories"] = ["STORY-", "PROJ-"]
        config["integration"] = {"production_branch": "master", "integration_branch": "dev"}
        cordel.write_json(self.config_path, config)

        result, output = self.check_branch("feature/PROJ-123-checkout", "dev")
        self.assertEqual(result, 0, output)
        result, output = self.check_branch("hotfix/PROJ-9", "master")
        self.assertEqual(result, 0, output)
        result, output = self.check_branch("feature/PROJ-123", "develop")
        self.assertEqual(result, 1)
        self.assertIn("destino(s) válido(s): dev", output)

    def test_check_rejects_identical_permanent_branches(self) -> None:
        config = cordel.load_config(self.config_path)
        config["project"]["repositories"] = ["."]
        config["integration"]["integration_branch"] = "main"
        cordel.write_json(self.config_path, config)

        output = io.StringIO()
        with redirect_stdout(output):
            result = cordel.check_project(self.root)

        self.assertEqual(result, 1)
        self.assertIn("devem ser diferentes", output.getvalue())

    def test_init_github_creates_pull_request_template_without_overwriting(self) -> None:
        template = self.root / ".github" / "pull_request_template.md"
        self.assertFalse(template.exists())

        with redirect_stdout(io.StringIO()):
            self.assertEqual(cordel.init_project(self.root, agents=(), github=True), 0)
        self.assertIn("Reviews necessários", template.read_text(encoding="utf-8"))

        template.write_text("template do projeto\n", encoding="utf-8")
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(cordel.init_project(self.root, agents=(), github=True), 0)
        self.assertEqual(template.read_text(encoding="utf-8"), "template do projeto\n")
        self.assertIn("Nenhum arquivo alterado", output.getvalue())

    def test_init_github_rejects_symbolic_link_outside_root(self) -> None:
        external = Path(self.temporary_directory.name) / "external-github"
        external.mkdir()
        try:
            (self.root / ".github").symlink_to(external, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"criação de link simbólico indisponível: {exc}")

        with redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "fora da raiz Cordel corrente"):
                cordel.init_project(self.root, agents=(), github=True)

        self.assertEqual(list(external.iterdir()), [])

    def test_branch_and_commit_vocabulary_is_documented(self) -> None:
        terms = ("feature", "release", "hotfix", "feat", "fix", "docs", "refactor", "chore")
        for document in (
            REPOSITORY_ROOT / "method" / "vocabulary.md",
            REPOSITORY_ROOT / "skill" / "cordel" / "references" / "integration.md",
        ):
            text = document.read_text(encoding="utf-8")
            missing = [term for term in terms if f"`{term}" not in text]
            self.assertEqual(missing, [], f"{document.name} não documenta: {missing}")


if __name__ == "__main__":
    unittest.main()
