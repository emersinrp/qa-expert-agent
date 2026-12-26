#!/usr/bin/env python3
"""Gera os pacotes de plugin a partir dos agentes e das skills do repo.

    python3 scripts/build_plugin.py          # atualiza plugins/ e gera o ZIP da OpenAI em dist/
    python3 scripts/build_plugin.py --check  # só confere se plugins/ está em dia (roda no CI)

plugins/qa-expert-agent/ vai para o git porque o diretório da Anthropic lê a pasta direto do
repositório e não aceita links simbólicos. Não edite nada lá: mude a fonte e rode este script.
A OpenAI não aceita agentes, então o ZIP leva o qa-expert convertido em skill; a revisão e a
triagem já estão nas skills test-review e flaky-triage.
"""
import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "qa-expert-agent"
PLUGIN = ROOT / "plugins" / NAME
ZIP = ROOT / "dist" / f"{NAME}-openai.zip"

# Trechos do qa-expert que falam de ferramentas e agentes que não existem no pacote da OpenAI.
OPENAI_SKILL_HEADER = """---
name: qa-expert
description: Use this skill for any testing task when it is not clear which testing skill fits, or when the task needs more than one. It inspects the project, picks the right skill (strategy, unit, API, E2E, contract, mobile, accessibility, performance, review, CI triage, reports) and sets the quality standards for the tests.
---
"""
OPENAI_LOADER = """Detect the test need from the request, then read the matching skill of this
plugin (`../<name>/SKILL.md`, relative to this file) before acting:
"""


def body(path):
    """O texto do agente sem o frontmatter do opencode."""
    return re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), count=1, flags=re.S)


def replace_section(text, start, end, new):
    """Troca de `start` até antes de `end`. Falha se o texto de origem mudou."""
    if text.count(start) != 1 or end not in text.split(start)[1]:
        raise SystemExit(f"qa-expert.md mudou: revise o trecho '{start}' em {Path(__file__).name}")
    before, after = text.split(start)
    return before + new + after[after.index(end):]


def skills():
    return {f"skills/{p.relative_to(ROOT / 'skills').as_posix()}": p.read_bytes()
            for p in sorted((ROOT / "skills").rglob("*")) if p.is_file() and not p.name.startswith(".")}


def claude_files():
    files = {
        ".claude-plugin/plugin.json": (ROOT / "packaging/claude.json").read_bytes(),
        ".claude-plugin/icon.png": (ROOT / "packaging/logo.png").read_bytes(),
        "README.md": (ROOT / "packaging/README.md").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
    }
    for source in [ROOT / "qa-expert.md", *sorted((ROOT / "agents").glob("*.md"))]:
        header = (ROOT / f"agents/claude/{source.stem}.yml").read_text(encoding="utf-8").strip()
        files[f"agents/{source.stem}.md"] = f"---\n{header}\n---\n{body(source)}".encode()
    return files | skills()


def openai_files():
    text = replace_section(body(ROOT / "qa-expert.md"), "Detect the test need from the request",
                           "\n- **What to test**", OPENAI_LOADER)
    text = replace_section(text, "**Companion agents.**", "**When in doubt:**", "")
    text = text.replace("`qa-reviewer`, or `test-review`", "`test-review`")
    text = text.replace("`qa-triage`, or `flaky-triage`", "`flaky-triage`")
    return {
        ".codex-plugin/plugin.json": (ROOT / "packaging/openai.json").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "assets/logo.png": (ROOT / "packaging/logo.png").read_bytes(),
        "skills/qa-expert/SKILL.md": (OPENAI_SKILL_HEADER + text).encode(),
    } | skills()


def outdated(files, folder):
    """Arquivos que faltam, sobram ou diferem em `folder`."""
    current = {p.relative_to(folder).as_posix(): p.read_bytes()
               for p in folder.rglob("*") if p.is_file() and p.name != ".DS_Store"}
    return sorted(n for n in files.keys() | current.keys() if files.get(n) != current.get(n))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="não grava; falha se plugins/ estiver desatualizado")
    args = parser.parse_args()

    files = claude_files()
    if args.check:
        stale = outdated(files, PLUGIN)
        for name in stale:
            print(f"ERRO: plugins/{NAME}/{name} está desatualizado")
        if stale:
            print("rode: python3 scripts/build_plugin.py")
        return 1 if stale else 0

    shutil.rmtree(PLUGIN, ignore_errors=True)
    for name, data in files.items():
        target = PLUGIN / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(openai_files().items()):
            archive.writestr(f"{NAME}/{name}", data)
    version = json.loads(files[".claude-plugin/plugin.json"])["version"]
    print(f"{NAME} {version}: {PLUGIN.relative_to(ROOT)}/ e {ZIP.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
