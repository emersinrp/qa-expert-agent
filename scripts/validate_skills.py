#!/usr/bin/env python3
"""Valida o conteúdo do repo: agente, skills e README.

    python3 scripts/validate_skills.py              # estrutura + sintaxe (offline)
    python3 scripts/validate_skills.py --packages   # + pacotes npm/PyPI e GitHub Actions
    python3 scripts/validate_skills.py --links      # + links

Só um "não existe" definitivo (404/410) reprova. Timeout, rate limit ou 5xx vira
aviso, para uma instabilidade de terceiros não bloquear um PR.

Requer PyYAML e curl. GITHUB_TOKEN é opcional (aumenta o rate limit da API do GitHub).
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
GONE = (404, 410)

# Placeholders e endpoints autenticados: não são páginas para visitar.
IGNORED_HOSTS = re.compile(
    r"^(localhost|127\.0\.0\.1|master|api-cloud\.browserstack\.com|hub-cloud\.browserstack\.com"
    r"|(.+\.)?example\.(com|net|org)|(.+\.)?(invalid|test|local))$"
)
# Nomes sem escopo entre crases só são tratados como pacote npm quando têm cara de plugin.
PLUGIN_NAME = re.compile(r"^(?:(?:cypress|playwright|jest|vitest|allure)-[a-z0-9-]+|[a-z0-9-]+-axe)$")
NOT_PACKAGES = {
    "a11y-axe",  # skill deste repo
    "allure-results", "allure-report", "allure-history", "allure-maven", "allure-pytest",
    "playwright-report",
}
NODE_BUILTINS = {"path", "fs", "fs/promises", "url", "crypto", "os", "child_process"}
PYPI_ALIASES = {"yaml": "pyyaml"}

BLOCK = re.compile(r"^([ \t]*)```([\w+-]*)[^\n]*\n(.*?)^\1```[ \t]*$", re.S | re.M)


# ── extração ────────────────────────────────────────────────────────────────
def split_frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("sem frontmatter YAML")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError("frontmatter não é um mapa YAML")
    return data, text[match.end():]


def code_blocks(text):
    """[(linguagem, código, linha inicial)]"""
    return [(m.group(2).lower(), m.group(3), text.count("\n", 0, m.start()) + 1)
            for m in BLOCK.finditer(text)]


def npm_packages(text):
    found = set(re.findall(r"(?<![\w/.@-])@[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9._-]*", text))
    for lang, code, _ in code_blocks(text):
        if lang not in {"js", "ts", "tsx", "jsx", "javascript", "typescript"}:
            continue
        for spec in re.findall(r"""(?:from|import|require\()\s*['"]([^'"]+)['"]""", code):
            if spec.startswith((".", "/", "http", "node:", "k6")) or spec in NODE_BUILTINS:
                continue
            parts = spec.split("/")
            found.add("/".join(parts[:2]) if spec.startswith("@") else parts[0])
    for token in re.findall(r"`([a-z0-9-]+)`", text):
        if PLUGIN_NAME.match(token) and token not in NOT_PACKAGES:
            found.add(token)
    return {name.rstrip(".") for name in found}


def pypi_packages(text):
    found = set()
    for lang, code, _ in code_blocks(text):
        if lang == "python":
            try:
                tree = ast.parse(code)
            except SyntaxError:
                continue  # reportado em check_syntax
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    found |= {alias.name.split(".")[0] for alias in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    found.add(node.module.split(".")[0])
        for args in re.findall(r"pip install ([^\n#&|]+)", code):
            found |= {re.split(r"[\[=<>~!]", a)[0] for a in args.split() if not a.startswith("-")}
    return {PYPI_ALIASES.get(n, n) for n in found if n and n not in sys.stdlib_module_names}


def action_refs(text):
    return set(re.findall(r"uses:\s*([\w.-]+/[\w.-]+)(?:/[\w./-]+)?@([\w.-]+)", text))


def links(text):
    found = set()
    for url in re.findall(r"https?://[^\s<>\"'`|\\\]]+", text):
        while url.endswith((".", ",", ";", ":", "*")) or (url.endswith(")") and url.count("(") < url.count(")")):
            url = url[:-1]
        host = urllib.parse.urlsplit(url).hostname or ""
        if any(c in url for c in "${}") or "." not in host or IGNORED_HOSTS.match(host):
            continue
        found.add(url.split("#")[0])
    return found


# ── checagens offline ───────────────────────────────────────────────────────
class UniqueKeyLoader(yaml.SafeLoader):
    """O PyYAML aceita chave repetida em silêncio; aqui ela é erro."""


def _unique_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"chave repetida: {key}", key_node.start_mark)
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def check_syntax(name, text):
    errors = []
    if len(re.findall(r"^[ \t]*```", text, re.M)) % 2:
        errors.append(f"{name}: bloco de código sem fechamento")
    for lang, code, line in code_blocks(text):
        try:
            if lang == "json":
                json.loads(code)
            elif lang in {"yaml", "yml"}:
                list(yaml.load_all(code, Loader=UniqueKeyLoader))
            elif lang == "python":
                ast.parse(code)
            elif lang in {"bash", "sh"}:
                run = subprocess.run(["bash", "-n"], input=code, text=True, capture_output=True)
                if run.returncode:
                    raise ValueError(run.stderr.strip())
        except (ValueError, SyntaxError, yaml.YAMLError) as exc:
            errors.append(f"{name}:{line}: bloco {lang} inválido: {' '.join(str(exc).split())}")
    return errors


def check_skill(directory, text):
    name = f"skills/{directory}/SKILL.md"
    try:
        meta, _ = split_frontmatter(text)
    except (ValueError, yaml.YAMLError) as exc:
        return [f"{name}: {exc}"]
    errors = []
    if meta.get("name") != directory:
        errors.append(f"{name}: name '{meta.get('name')}' difere da pasta '{directory}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", directory) or len(directory) > 64:
        errors.append(f"{name}: nome precisa ser kebab-case com até 64 caracteres")
    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"{name}: description vazia")
    elif len(description) > 1024:
        errors.append(f"{name}: description com {len(description)} caracteres (máximo 1024)")
    return errors


def check_agent(name, text):
    try:
        meta, _ = split_frontmatter(text)
    except (ValueError, yaml.YAMLError) as exc:
        return [f"{name}: {exc}"]
    errors = []
    if not meta.get("description"):
        errors.append(f"{name}: description vazia")
    # No opencode, omitir `model` já herda o modelo da sessão; `inherit` só existe no Claude Code.
    if "model" in meta and "/" not in str(meta["model"]):
        errors.append(f"{name}: model '{meta['model']}' não é provedor/modelo (omita para herdar o da sessão)")
    return errors


def check_claude_header(name, text):
    """agents/claude/<name>.yml: vira o frontmatter do agente no Claude Code."""
    path = f"agents/claude/{name}.yml"
    try:
        meta = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"{path}: {exc}"]
    if not isinstance(meta, dict):
        return [f"{path}: não é um mapa YAML"]
    errors = []
    if meta.get("name") != name:
        errors.append(f"{path}: name '{meta.get('name')}' difere do arquivo")
    if not meta.get("description"):
        errors.append(f"{path}: description vazia")
    return errors


def check_pairs(agents, headers):
    """Cada agente tem o seu cabeçalho do Claude, e vice-versa."""
    return ([f"agents/claude/{a}.yml não existe" for a in agents if a not in headers]
            + [f"agents/claude/{h}.yml não tem agente correspondente" for h in headers if h not in agents])


def check_catalog(skills, documents, agents):
    """Skills e agentes são roteados/documentados, e as contagens 'N skills'/'N agentes' batem."""
    errors = []
    for name in ("qa-expert.md", "README.md"):
        errors += [f"{name}: skill '{s}' não é citada" for s in skills if f"`{s}`" not in documents[name]]
    errors += [f"README.md: agente '{a}' não é citado" for a in agents if f"`{a}`" not in documents["README.md"]]
    for name in ("README.md", "install.sh"):
        for articles, noun, total in (("as|mesmas", "skills", len(skills)), ("os|mesmos", "agentes", len(agents))):
            for count in re.findall(rf"(?:\b(?:{articles}) |\()(\d+) {noun}\b", documents[name]):
                if int(count) != total:
                    errors.append(f"{name}: diz '{count} {noun}', mas há {total}")
    return errors


# ── checagens online ────────────────────────────────────────────────────────
def http_status(url, headers=None):
    """Status HTTP (curl, por não depender dos certificados do Python), ou None sem resposta."""
    config = "".join(f'header = "{k}: {v}"\n' for k, v in (headers or {}).items())
    status = None
    for _ in range(2):
        run = subprocess.run(
            ["curl", "-sSL", "--config", "-", "-o", os.devnull, "-w", "%{http_code}", "--max-time", "12",
             "-A", "Mozilla/5.0 (compatible; link-check)", url],
            input=config, text=True, capture_output=True)
        status = int(run.stdout[-3:] or 0) or None
        if status and status < 500 and status != 429:
            break
    return status


def classify(status):
    if status is not None and 200 <= status < 400:
        return "ok"
    return "error" if status in GONE else "warning"


def inconclusive(kind, total, warnings):
    """Se quase nada respondeu, a checagem não aconteceu: isso reprova, não passa."""
    if total and warnings * 2 > total:
        return [f"{kind}: {warnings} de {total} sem resposta conclusiva; a checagem não vale"]
    return []


def probe(kind, documents, extract, to_url, headers=None):
    """Checa cada alvo uma vez; devolve (total, erros, avisos) com os arquivos que o citam."""
    where = {}
    for name, text in documents.items():
        for target in extract(text):
            where.setdefault(target, []).append(name)
    with ThreadPoolExecutor(16) as pool:
        statuses = pool.map(lambda t: http_status(to_url(t), headers), where)
    result = {"error": [], "warning": []}
    for (target, names), status in zip(where.items(), statuses):
        verdict = classify(status)
        if verdict != "ok":
            label = "@".join(target) if isinstance(target, tuple) else target
            result[verdict].append(f"{kind} {label} → {status or 'sem resposta'} ({', '.join(names)})")
    return len(where), result["error"], result["warning"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--packages", action="store_true", help="checa npm, PyPI e GitHub Actions")
    parser.add_argument("--links", action="store_true", help="checa links")
    args = parser.parse_args()

    skill_files = {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("skills/*/SKILL.md"))}
    documents = {n: (ROOT / n).read_text(encoding="utf-8") for n in ("qa-expert.md", "README.md", "install.sh")}
    agent_files = {p.stem: p for p in [ROOT / "qa-expert.md", *sorted(ROOT.glob("agents/*.md"))]}
    agent_texts = {str(p.relative_to(ROOT)): p.read_text(encoding="utf-8") for p in agent_files.values()}
    headers = {p.stem: p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("agents/claude/*.yml"))}
    errors, warnings, counts = [], [], {}

    if not skill_files:
        errors.append("nenhuma skill encontrada em skills/*/SKILL.md")
    for directory, text in skill_files.items():
        errors += check_skill(directory, text)
    for name, text in agent_texts.items():
        errors += check_agent(name, text)
    for name, text in headers.items():
        errors += check_claude_header(name, text)
    errors += check_pairs(list(agent_files), list(headers))
    errors += check_catalog(list(skill_files), documents, list(agent_files))

    pages = {k: v for k, v in documents.items() if k.endswith(".md")}
    pages.update(agent_texts)
    pages["packaging/README.md"] = (ROOT / "packaging/README.md").read_text(encoding="utf-8")
    pages.update({f"skills/{d}/SKILL.md": t for d, t in skill_files.items()})
    for name, text in pages.items():
        errors += check_syntax(name, text)

    jobs = []
    if args.packages:
        token = os.environ.get("GITHUB_TOKEN")
        github = {"Authorization": f"Bearer {token}"} if token else None
        jobs += [
            ("npm", npm_packages, lambda n: f"https://registry.npmjs.org/{n.replace('/', '%2f')}", None),
            ("pypi", pypi_packages, lambda n: f"https://pypi.org/pypi/{n}/json", None),
            ("action", action_refs, lambda a: f"https://api.github.com/repos/{a[0]}/commits/{a[1]}", github),
        ]
    if args.links:
        jobs.append(("link", links, lambda url: url, None))
    for kind, extract, to_url, headers in jobs:
        counts[kind], found_errors, found_warnings = probe(kind, pages, extract, to_url, headers)
        errors += found_errors + inconclusive(kind, counts[kind], len(found_warnings))
        warnings += found_warnings

    for message in warnings:
        print(f"aviso: {message}")
    for message in errors:
        print(f"ERRO: {message}")
    checked = "".join(f", {n} {kind}" for kind, n in counts.items())
    print(f"{len(skill_files)} skills, {len(agent_files)} agente(s){checked}: {len(errors)} erro(s), {len(warnings)} aviso(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
