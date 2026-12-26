"""Extrai os scripts embutidos nas skills e confere que eles não aprovam em silêncio."""
import datetime
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def block(skill, language, marker):
    text = (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8")
    return next(b for b in re.findall(rf"```{language}\n(.*?)```", text, re.S) if marker in b)


class ScriptCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def run_script(self, code, *args):
        return subprocess.run([sys.executable, "-c", code, *args], cwd=self.dir, capture_output=True, text=True)


class MutantGate(ScriptCase):
    COMPLETE = {"killed": 5, "survived": 0, "total": 5, "no_tests": 0, "skipped": 0, "suspicious": 0,
                "timeout": 0, "check_was_interrupted_by_user": 0, "segfault": 0}

    def gate(self, **changes):
        stats = self.dir / "mutants/mutmut-cicd-stats.json"
        stats.parent.mkdir(exist_ok=True)
        stats.write_text(json.dumps(self.COMPLETE | changes))
        return self.run_script(block("test-review", "python", "mutmut-cicd-stats"))

    def test_complete_run_passes(self):
        self.assertEqual(self.gate().returncode, 0)
        self.assertEqual(self.gate(killed=3, timeout=1, skipped=1).returncode, 0)

    def test_survivor_fails(self):
        self.assertIn("1 survived", self.gate(killed=4, survived=1).stderr)

    def test_interrupted_run_is_not_evaluated(self):
        # números de uma interrupção real no mutmut 3.10.0: a flag continua em 0
        run = self.gate(killed=8, total=80)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("not evaluated", run.stderr)

    def test_crashed_mutants_are_not_evaluated(self):
        self.assertIn("not evaluated", self.gate(killed=0, segfault=3, suspicious=2).stderr)

    def test_no_mutants_is_not_evaluated(self):
        self.assertIn("not evaluated", self.gate(killed=0, total=0).stderr)


class QuarantineCheck(ScriptCase):
    def check(self, content=None, name="perfil.spec.ts", days=7, folder="e2e"):
        if content is not None:
            path = self.dir / "e2e" / name
            path.parent.mkdir(exist_ok=True)
            expires = datetime.date.today() + datetime.timedelta(days=days)
            path.write_text(content.replace("DATE", expires.isoformat()))
        return self.run_script(block("flaky-triage", "python", "QUARANTINE"), folder)

    VALID = "// QUARANTINE ticket=QA-1 owner=ana expires=DATE cause=x\ntest('a', { tag: '@quarantine' }, f);\n"

    def test_valid_quarantine_passes(self):
        run = self.check(self.VALID)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(self.check(self.VALID, days=14).returncode, 0)

    def test_expired_fails_in_every_language(self):
        for name in ("a.ts", "a.tsx", "a.js", "a.jsx", "a.mjs", "a.cjs", "a.py", "a.java", "a.kt", "a.cs"):
            with self.subTest(name):
                run = self.check(self.VALID, name=name, days=-1)
                self.assertIn("expired", run.stderr)
                (self.dir / "e2e" / name).unlink()

    def test_too_far_away_fails(self):
        self.assertIn("14 days", self.check(self.VALID, days=15).stderr)

    def test_invalid_date_names_the_line(self):
        run = self.check(self.VALID.replace("DATE", "amanha"))
        self.assertIn("perfil.spec.ts:1: invalid date", run.stderr)

    def test_tag_without_comment_fails(self):
        for line in ("test('a', { tag: '@quarantine' }, f);", "@pytest.mark.quarantine", '@Tag("quarantine")'):
            with self.subTest(line):
                self.assertIn("without", self.check(line + "\n").stderr)

    def test_one_comment_does_not_cover_two_tests(self):
        self.assertIn(":3: ", self.check(self.VALID + "test('b', { tag: '@quarantine' }, f);\n").stderr)

    def test_missing_folder_fails(self):
        self.assertIn("no test files", self.check(folder="nao-existe").stderr)

    def test_workflow_runs_the_check_and_survives_an_empty_quarantine(self):
        jobs = yaml.safe_load(block("flaky-triage", "yaml", "@quarantine"))["jobs"]
        commands = {name: "\n".join(s.get("run", "") for s in job["steps"]) for name, job in jobs.items()}
        self.assertIn("check_quarantine.py", commands["e2e"])
        self.assertIn("--pass-with-no-tests", commands["quarantine"])


if __name__ == "__main__":
    unittest.main()
