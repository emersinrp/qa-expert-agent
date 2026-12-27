"""Revisor e triagem leem e executam, mas não editam nem delegam a edição."""
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from validate_skills import split_frontmatter  # noqa: E402

AGENTS = sorted(ROOT.glob("agents/*.md"))


class AnswerLanguage(unittest.TestCase):
    def test_every_agent_follows_the_language_of_the_request(self):
        for path in [ROOT / "qa-expert.md", *AGENTS]:
            with self.subTest(path.stem):
                _, body = split_frontmatter(path.read_text(encoding="utf-8"))
                # Nomear o idioma antes de abrir arquivos é o que segura a regra: sem isso, o Sonnet
                # responde em português a pedidos em inglês quando o projeto está em português.
                self.assertIn("Your first line, before any tool call, names", body)
                self.assertTrue(body.strip().endswith("as they are in the source."))
                # Um formato de resposta em português também puxa a resposta para o português.
                self.assertIsNone(re.search(r"PT-BR|[ãõçáéíóúâêô]", body.replace("Respondendo em português", "")))


class ReadOnlyAgents(unittest.TestCase):
    def test_reviewer_exists(self):
        self.assertIn("qa-reviewer", [p.stem for p in AGENTS])

    def test_triage_exists(self):
        self.assertIn("qa-triage", [p.stem for p in AGENTS])

    def test_opencode_denies_edit_and_delegation(self):
        for path in AGENTS:
            with self.subTest(path.stem):
                meta, _ = split_frontmatter(path.read_text(encoding="utf-8"))
                self.assertEqual(meta["mode"], "subagent")
                self.assertEqual(meta["permission"], {"edit": "deny", "task": "deny", "bash": "ask"})

    def test_claude_allows_only_reading_and_running(self):
        for path in AGENTS:
            with self.subTest(path.stem):
                header = yaml.safe_load((ROOT / f"agents/claude/{path.stem}.yml").read_text(encoding="utf-8"))
                self.assertEqual(header["tools"], "Read, Grep, Glob, Bash, Skill")

    def test_qa_expert_is_chosen_for_unit_tests(self):
        meta, _ = split_frontmatter((ROOT / "qa-expert.md").read_text(encoding="utf-8"))
        claude = yaml.safe_load((ROOT / "agents/claude/qa-expert.yml").read_text(encoding="utf-8"))
        for description in (meta["description"], claude["description"]):
            self.assertRegex(description, r"(?i)\bunit\b")
            self.assertRegex(description, "(?i)vitest")


if __name__ == "__main__":
    unittest.main()
