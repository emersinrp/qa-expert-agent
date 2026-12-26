"""Extrai o gerador embutido em skills/test-dashboards e roda de ponta a ponta."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills/test-dashboards/SKILL.md"
PASS = '<testcase name="ok" time="0.1"/>'
FAIL = '<testcase name="ruim"><failure message="&lt;script&gt;x&lt;/script&gt;"/></testcase>'
SKIP = '<testcase name="pulado"><skipped/></testcase>'


class Dashboard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        code = re.search(r"```python\n(#!/usr/bin/env python3\n.*?)^```", SKILL.read_text(encoding="utf-8"), re.S | re.M)
        (self.dir / "gen.py").write_text(code.group(1), encoding="utf-8")

    def run_generator(self, xml, *args):
        (self.dir / "r.xml").write_text(xml, encoding="utf-8")
        return subprocess.run([sys.executable, "gen.py", "r.xml", "-o", "out.html", *args],
                              cwd=self.dir, text=True, capture_output=True)

    def suite(self, *cases):
        return f'<testsuite name="s">{"".join(cases)}</testsuite>'

    def test_skipped_does_not_lower_pass_rate(self):
        run = self.run_generator(self.suite(PASS, FAIL, SKIP))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("1/2 passed (50.0%), 1 failed, 1 skipped", run.stdout)

    def test_skipped_does_not_trip_the_gate(self):
        self.assertEqual(self.run_generator(self.suite(PASS, SKIP), "--fail-under", "100").returncode, 0)

    def test_failure_trips_the_gate(self):
        self.assertEqual(self.run_generator(self.suite(PASS, FAIL), "--fail-under", "95").returncode, 1)

    def test_all_skipped_does_not_pass_the_gate(self):
        self.assertEqual(self.run_generator(self.suite(SKIP), "--fail-under", "95").returncode, 1)

    def test_messages_are_escaped(self):
        self.run_generator(self.suite(FAIL))
        html = (self.dir / "out.html").read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)

    def test_dtd_is_refused(self):
        run = self.run_generator('<!DOCTYPE x>' + self.suite(PASS))
        self.assertIn("not allowed", run.stderr)


if __name__ == "__main__":
    unittest.main()
