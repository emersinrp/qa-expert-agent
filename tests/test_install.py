"""Roda o install.sh a partir do checkout local, em pastas temporárias."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent.name for p in ROOT.glob("skills/*/SKILL.md"))


class Install(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name) / "config"

    def run_installer(self, target, source=ROOT):
        env = {**os.environ, "QA_EXPERT_SOURCE": str(source),
               "OPENCODE_CONFIG_DIR": str(self.config), "CLAUDE_CONFIG_DIR": str(self.config)}
        return subprocess.run(["bash", str(ROOT / "install.sh"), target], env=env, text=True, capture_output=True)

    def install(self, target):
        run = self.run_installer(target)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return run.stdout

    def backups(self):
        return sorted(p.relative_to(self.config / "backups").parts[1:]
                      for p in self.config.glob("backups/**/*") if p.is_file())

    def test_opencode_copies_agent_and_skills(self):
        self.install("opencode")
        self.assertEqual((self.config / "agents/qa-expert.md").read_bytes(), (ROOT / "qa-expert.md").read_bytes())
        self.assertEqual(sorted(p.name for p in (self.config / "skills").iterdir()), SKILLS)

    def test_only_claude_gets_model_inherit(self):
        for target, expected in (("opencode", None), ("claude", "inherit")):
            with self.subTest(target):
                self.install(target)
                text = (self.config / "agents/qa-expert.md").read_text(encoding="utf-8")
                self.assertEqual(yaml.safe_load(text.split("---\n", 2)[1]).get("model"), expected)

    def test_claude_frontmatter_covers_every_area(self):
        self.install("claude")
        text = (self.config / "agents/qa-expert.md").read_text(encoding="utf-8")
        _, header, body = text.split("---\n", 2)
        meta = yaml.safe_load(header)
        self.assertEqual(meta["name"], "qa-expert")
        for area in ("API", "dashboards", "accessibility", "contract", "performance", "mobile"):
            self.assertIn(area, meta["description"])
        self.assertTrue(body.lstrip().startswith("You are the **qa-expert**"))

    def test_readme_shows_the_same_claude_frontmatter(self):
        self.install("claude")
        header = (self.config / "agents/qa-expert.md").read_text(encoding="utf-8").split("---\n", 2)[1]
        self.assertIn(header, (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_reinstall_without_changes_creates_no_backup(self):
        self.install("opencode")
        self.install("opencode")
        self.assertEqual(self.backups(), [])

    def test_customized_files_are_backed_up(self):
        self.install("opencode")
        (self.config / "skills/cypress/SKILL.md").write_text("minha versão")
        (self.config / "agents/qa-expert.md").write_text("meu agente")
        output = self.install("opencode")
        self.assertEqual(self.backups(), [("agents", "qa-expert.md"), ("skills", "cypress", "SKILL.md")])
        self.assertIn("backup", output)
        saved = next(self.config.glob("backups/*/skills/cypress/SKILL.md"))
        self.assertEqual(saved.read_text(), "minha versão")

    def test_customized_agent_is_backed_up(self):
        mine = self.config / "agents/qa-reviewer.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("meu revisor")
        self.install("opencode")
        self.assertNotEqual(mine.read_text(), "meu revisor")
        self.assertEqual(self.backups(), [("agents", "qa-reviewer.md")])
        self.assertEqual(next(self.config.glob("backups/*/agents/qa-reviewer.md")).read_text(), "meu revisor")

    def copy_of_repo(self):
        source = Path(self.enterContext(tempfile.TemporaryDirectory()))
        shutil.copy(ROOT / "qa-expert.md", source)
        for folder in ("skills", "agents"):
            shutil.copytree(ROOT / folder, source / folder)
        return source

    def test_missing_claude_header_aborts_before_writing(self):
        for header in sorted(p.name for p in ROOT.glob("agents/claude/*.yml")):
            with self.subTest(header):
                source = self.copy_of_repo()
                (source / "agents/claude" / header).unlink()
                run = self.run_installer("claude", source)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(f"agents/claude/{header}", run.stderr)
                self.assertFalse(self.config.exists())

    def test_missing_skills_folder_aborts_before_writing(self):
        for target in ("opencode", "claude"):
            for case in ("sem a pasta", "pasta vazia"):
                with self.subTest(target=target, case=case):
                    source = self.copy_of_repo()
                    shutil.rmtree(source / "skills")
                    if case == "pasta vazia":
                        (source / "skills").mkdir()
                    run = self.run_installer(target, source)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn("pacote inválido: skills/", run.stderr)
                    self.assertFalse(self.config.exists())

    def test_claude_header_without_final_newline(self):
        source = self.copy_of_repo()
        (source / "agents/extra.md").write_text("---\ndescription: x\n---\n\nCorpo.\n")
        (source / "agents/claude/extra.yml").write_text("name: extra\ndescription: para o Claude")
        self.assertEqual(self.run_installer("claude", source).returncode, 0)
        self.assertEqual((self.config / "agents/extra.md").read_text(),
                         "---\nname: extra\ndescription: para o Claude\n---\n\nCorpo.\n")

    def test_banner_announces_every_agent(self):
        agents = 1 + len(list(ROOT.glob("agents/*.md")))
        self.assertIn(f"instalando {agents} agentes + {len(SKILLS)} skills", self.install("opencode"))

    def test_every_agent_is_installed(self):
        source = self.copy_of_repo()
        (source / "agents/extra.md").write_text("---\ndescription: x\nmode: subagent\n---\n\nCorpo.\n")
        (source / "agents/claude/extra.yml").write_text("name: extra\ndescription: para o Claude\n")
        self.assertEqual(self.run_installer("opencode", source).returncode, 0)
        installed = self.config / "agents/extra.md"
        self.assertEqual(installed.read_text(), (source / "agents/extra.md").read_text())
        self.assertEqual(self.run_installer("claude", source).returncode, 0)
        self.assertEqual(installed.read_text(), "---\nname: extra\ndescription: para o Claude\n---\n\nCorpo.\n")
        self.assertEqual(sorted(p.name for p in (self.config / "agents").iterdir()),
                         sorted(["qa-expert.md", "extra.md"] + [p.name for p in ROOT.glob("agents/*.md")]))

    def test_unrelated_skills_are_untouched(self):
        other = self.config / "skills/minha-skill/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("x")
        self.install("opencode")
        self.assertEqual(other.read_text(), "x")


if __name__ == "__main__":
    unittest.main()
