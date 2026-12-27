"""Os pacotes de plugin saem das mesmas fontes e respeitam as regras das duas lojas."""
import json
import re
import struct
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_plugin  # noqa: E402
from validate_skills import split_frontmatter  # noqa: E402

SKILLS = {p.parent.name for p in ROOT.glob("skills/*/SKILL.md")}


class ClaudePlugin(unittest.TestCase):
    def setUp(self):
        self.files = build_plugin.claude_files()

    def test_committed_folder_is_up_to_date(self):
        self.assertEqual(build_plugin.outdated(self.files, build_plugin.PLUGIN), [],
                         "rode: python3 scripts/build_plugin.py")

    def test_outdated_reports_changed_missing_and_extra_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in {"igual": b"1", "mudou": b"velho", "sobra": b"1"}.items():
                (Path(tmp) / name).write_bytes(data)
            wanted = {"igual": b"1", "mudou": b"novo", "falta": b"1"}
            self.assertEqual(build_plugin.outdated(wanted, Path(tmp)), ["falta", "mudou", "sobra"])

    def test_has_every_agent_and_skill(self):
        self.assertEqual({n for n in self.files if n.startswith("agents/")},
                         {"agents/qa-expert.md", "agents/qa-reviewer.md", "agents/qa-triage.md"})
        self.assertEqual({n.split("/")[1] for n in self.files if n.startswith("skills/")}, SKILLS)

    def test_agents_use_the_claude_header(self):
        for name in ("qa-expert", "qa-reviewer", "qa-triage"):
            with self.subTest(name):
                meta, body = split_frontmatter(self.files[f"agents/{name}.md"].decode())
                header = yaml.safe_load((ROOT / f"agents/claude/{name}.yml").read_text(encoding="utf-8"))
                self.assertEqual(meta, header)
                self.assertTrue(body.strip().startswith(f"You are the **{name}**"))

    def test_marketplace_points_to_the_plugin(self):
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        [entry] = market["plugins"]
        manifest = json.loads((ROOT / entry["source"] / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(entry["name"], manifest["name"])


    def test_listing_links_point_to_files_in_this_repo(self):
        manifest = json.loads(self.files[".claude-plugin/plugin.json"])
        for key in ("documentationUrl", "privacyPolicyUrl"):
            path = manifest[key].removeprefix(f"{manifest['repository']}/blob/master/")
            self.assertTrue((ROOT / path).is_file(), manifest[key])
        self.assertEqual(manifest["supportUrl"], f"{manifest['repository']}/issues")

    def test_readme_declares_every_service_named_in_the_skills(self):
        """O diretório reprova destino de dados não declarado."""
        readme = self.files["README.md"].decode()
        text = "".join(d.decode() for n, d in self.files.items() if n.startswith("skills/"))
        for service in ("GitHub Actions", "BrowserStack", "Sauce Labs", "LambdaTest", "Firebase Test Lab",
                        "AWS Device Farm", "Maestro Cloud", "Cypress Cloud", "Pact Broker", "PactFlow",
                        "InfluxDB", "Prometheus", "Grafana"):
            with self.subTest(service):
                self.assertIn(service.lower().replace(" ", "-"), text.lower().replace(" ", "-"))
                self.assertIn(service, readme)

    def test_no_image_or_font_besides_the_icon(self):
        """O diretório recusa plugin novo com imagem, ou com ícone e texto que cite arquivo de imagem (v0.4.1)."""
        kinds = r"\.(?:png|jpe?g|gif|svg|webp|ico|bmp|avif|tiff?|woff2?|ttf|otf|eot)\b"
        icon = ".claude-plugin/icon.png"
        self.assertEqual([n for n in self.files if re.search(kinds, n, re.I)], [icon])
        for name, data in self.files.items():
            if name != icon:
                with self.subTest(name):
                    self.assertIsNone(re.search(kinds + r"|data:(?:image|font)/", data.decode(), re.I))


class OpenAIPlugin(unittest.TestCase):
    def setUp(self):
        self.files = build_plugin.openai_files()
        self.manifest = json.loads(self.files[".codex-plugin/plugin.json"])

    def test_has_every_skill_plus_the_router_and_no_agents(self):
        self.assertEqual({n.split("/")[1] for n in self.files if n.startswith("skills/")}, SKILLS | {"qa-expert"})
        self.assertFalse([n for n in self.files if n.startswith("agents/")])

    def test_skills_do_not_mention_other_tools_or_missing_agents(self):
        for name, data in self.files.items():
            if name.endswith("SKILL.md"):
                with self.subTest(name):
                    self.assertIsNone(re.search(r"claude|opencode|qa-reviewer|qa-triage", data.decode(), re.I))

    def test_router_only_names_packaged_skills(self):
        meta, body = split_frontmatter(self.files["skills/qa-expert/SKILL.md"].decode())
        self.assertEqual(meta["name"], "qa-expert")
        self.assertLessEqual(len(meta["description"]), 1024)
        self.assertEqual({s for s in SKILLS if f"`{s}`" in body}, SKILLS)

    def test_listing_limits(self):
        listing = self.manifest["interface"]
        translation = self.manifest["extensions"]["com.openai"]["publication"]["translations"]["pt-BR"]
        for text in (listing["displayName"], listing["shortDescription"], translation["subtitle"]):
            self.assertLessEqual(len(text), 30, text)
        self.assertLessEqual(len(listing["longDescription"]), 4000)
        self.assertLessEqual(len(listing["defaultPrompt"]), 3)
        for prompt in listing["defaultPrompt"]:
            self.assertLessEqual(len(prompt), 128)

    def test_listing_links_are_https_and_match_this_repo(self):
        """As diretrizes da OpenAI pedem política de privacidade e suporte em todo envio."""
        listing, repo = self.manifest["interface"], self.manifest["repository"]
        self.assertEqual(listing["supportURL"], f"{repo}/issues")
        self.assertTrue(repo.startswith("https://"))
        path = listing["privacyPolicyURL"].removeprefix(f"{repo}/blob/master/")
        self.assertTrue((ROOT / path).is_file(), listing["privacyPolicyURL"])

    def test_package_follows_the_submission_rules(self):
        """https://developers.openai.com/plugins/deploy/submission-errors"""
        listing = self.manifest["interface"]
        self.assertEqual(listing["category"], "Developer Tools")
        self.assertLessEqual(len(self.manifest["keywords"]), 25)
        self.assertEqual(len(set(listing["defaultPrompt"])), len(listing["defaultPrompt"]))
        for text in (*listing["defaultPrompt"], *listing["capabilities"], listing["displayName"],
                     listing["shortDescription"], listing["developerName"]):
            self.assertRegex(text, r"^\S(?:[^\n@]*\S)?$")
        self.assertFalse([n for n in self.files if n in (".app.json", ".mcp.json", "mcp.json") or "hooks" in n])
        names = []
        for name, data in self.files.items():
            if name.startswith("skills/"):
                with self.subTest(name):
                    self.assertRegex(name, r"^skills/[a-z0-9][a-z0-9-]*/SKILL\.md$")
                    meta, body = split_frontmatter(data.decode())
                    names.append(meta["name"])
                    self.assertTrue(body.strip())
                    self.assertLessEqual(len(meta["description"]), 1024)
                    self.assertLessEqual(len(f"{self.manifest['name']}:{meta['name']}"), 64)
                    invisible = [c for c in meta["description"] if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp")]
                    self.assertEqual([c for c in invisible if c != "\n"], [])
        self.assertEqual(len(names), len(set(names)))

    def test_logo_is_a_square_png(self):
        for key in ("logo", "composerIcon"):
            data = self.files[self.manifest["interface"][key].removeprefix("./")]
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", data[16:24]), (512, 512))


class Versions(unittest.TestCase):
    def test_manifests_and_changelog_agree(self):
        latest = re.search(r"^## \[([\d.]+)\]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
        for name in ("claude", "openai"):
            manifest = json.loads((ROOT / f"packaging/{name}.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], latest, name)


if __name__ == "__main__":
    unittest.main()
