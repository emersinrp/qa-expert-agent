import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import validate_skills as v  # noqa: E402


def skill(name="demo", description="Use para demo."):
    return f"---\nname: {name}\ndescription: {description}\n---\n\n# Demo\n"


class Skill(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(v.check_skill("demo", skill()), [])

    def test_name_must_match_directory(self):
        self.assertIn("difere da pasta", v.check_skill("demo", skill(name="outra"))[0])

    def test_description_limits(self):
        self.assertIn("vazia", v.check_skill("demo", skill(description=""))[0])
        self.assertIn("máximo 1024", v.check_skill("demo", skill(description="x" * 1025))[0])

    def test_missing_or_broken_frontmatter(self):
        self.assertIn("sem frontmatter", v.check_skill("demo", "# Demo\n")[0])
        self.assertEqual(len(v.check_skill("demo", "---\nname: [x\n---\n")), 1)


class Agent(unittest.TestCase):
    def test_valid_with_or_without_model(self):
        for model in ("", "model: anthropic/claude-x\n"):
            with self.subTest(model):
                self.assertEqual(v.check_agent("a.md", f"---\ndescription: x\n{model}---\n"), [])

    def test_opencode_model_needs_a_provider(self):
        # opencode lê "inherit" como nome de provedor: "Model not found: inherit/."
        text = "---\ndescription: x\nmodel: inherit\n---\n"
        self.assertIn("provedor/modelo", v.check_agent("a.md", text)[0])

    def test_broken_agent(self):
        self.assertIn("vazia", v.check_agent("a.md", "---\nmode: subagent\n---\n")[0])
        self.assertIn("sem frontmatter", v.check_agent("a.md", "# x\n")[0])


class ClaudeHeader(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(v.check_claude_header("a", "name: a\ndescription: x\n"), [])

    def test_name_and_description(self):
        self.assertIn("difere", v.check_claude_header("a", "name: b\ndescription: x\n")[0])
        self.assertIn("vazia", v.check_claude_header("a", "name: a\n")[0])
        self.assertIn("agents/claude/a.yml", v.check_claude_header("a", "name: [x\n")[0])

    def test_agents_and_headers_must_pair(self):
        self.assertEqual(v.check_pairs(["a"], ["a"]), [])
        self.assertEqual(v.check_pairs(["a"], ["b"]), [
            "agents/claude/a.yml não existe", "agents/claude/b.yml não tem agente correspondente"])


class Catalog(unittest.TestCase):
    def test_unrouted_skill_and_wrong_count(self):
        docs = {"qa-expert.md": "`a`", "README.md": "`a` `b` as 3 skills", "install.sh": "as 2 skills"}
        self.assertEqual(v.check_catalog(["a", "b"], docs, []), [
            "qa-expert.md: skill 'b' não é citada", "README.md: diz '3 skills', mas há 2"])

    def test_count_in_parentheses_is_checked(self):
        docs = {"qa-expert.md": "`a`", "README.md": "`a` heurísticas (12 skills no bundle)", "install.sh": ""}
        self.assertEqual(v.check_catalog(["a"], docs, []), ["README.md: diz '12 skills', mas há 1"])

    def test_uncited_agent_and_wrong_agent_count(self):
        docs = {"qa-expert.md": "`a`", "README.md": "`a` `x` os 3 agentes; framework com 19 agentes", "install.sh": ""}
        self.assertEqual(v.check_catalog(["a"], docs, ["x", "y"]), [
            "README.md: agente 'y' não é citado", "README.md: diz '3 agentes', mas há 2"])


class Syntax(unittest.TestCase):
    def test_valid_blocks(self):
        text = "```json\n{}\n```\n```yaml\na: 1\n---\n- b\n```\n```python\nx = 1\n```\n```bash\necho ok\n```\n"
        self.assertEqual(v.check_syntax("f", text), [])

    def test_invalid_blocks(self):
        for lang, code in (("json", "{,}"), ("yaml", "a: 1\na: 2"), ("python", "def"), ("bash", "if true")):
            with self.subTest(lang):
                self.assertEqual(len(v.check_syntax("f", f"```{lang}\n{code}\n```\n")), 1)

    def test_unclosed_fence(self):
        self.assertIn("sem fechamento", v.check_syntax("f", "```ts\nx\n")[0])


class Extraction(unittest.TestCase):
    def test_npm(self):
        text = ("`cypress-axe` e `@axe-core/playwright`, `allure-results`, a@b.com\n"
                "```ts\nimport x from '@scope/pkg/deep';\nimport 'ajv';\nimport y from './local';\n"
                "import http from 'k6/http';\nimport p from 'path';\n```\n")
        self.assertEqual(v.npm_packages(text), {"cypress-axe", "@axe-core/playwright", "@scope/pkg", "ajv"})

    def test_pypi(self):
        text = "```python\nimport os, httpx\nfrom locust import task\n```\n```bash\npip install -U 'x' pytest==8\n```\n"
        self.assertLessEqual({"httpx", "locust", "pytest"}, v.pypi_packages(text))
        self.assertNotIn("os", v.pypi_packages(text))

    def test_actions(self):
        self.assertEqual(v.action_refs("- uses: actions/checkout@v7\n- uses: a/b/sub@main"),
                         {("actions/checkout", "v7"), ("a/b", "main")})

    def test_links(self):
        text = ("(https://a.dev/x). https://a.dev/y#z https://a.dev/w_(q) http://localhost:3000 "
                "https://staging.example.com https://a.dev/${X}")
        self.assertEqual(v.links(text), {"https://a.dev/x", "https://a.dev/y", "https://a.dev/w_(q)"})


class Classify(unittest.TestCase):
    def test_only_definitive_absence_fails(self):
        self.assertEqual([v.classify(s) for s in (200, 404, 410, 403, 429, 503, None)],
                         ["ok", "error", "error", "warning", "warning", "warning", "warning"])


class Inconclusive(unittest.TestCase):
    def test_mostly_unanswered_fails(self):
        self.assertEqual(len(v.inconclusive("npm", 10, 6)), 1)
        self.assertEqual(v.inconclusive("npm", 10, 5), [])
        self.assertEqual(v.inconclusive("npm", 0, 0), [])


if __name__ == "__main__":
    unittest.main()
