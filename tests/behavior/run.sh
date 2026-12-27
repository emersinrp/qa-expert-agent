#!/usr/bin/env bash
#
# Roda um caso de comportamento com um modelo real (consome tokens; fica fora do CI).
#
#   MODEL=sonnet tests/behavior/run.sh review com   # com o agente e as skills do checkout
#   MODEL=sonnet tests/behavior/run.sh review sem   # só o modelo, para comparar
#   PROMPT=prompt.en.md MODEL=sonnet tests/behavior/run.sh review com   # pedido em inglês
#
# O gabarito nunca é copiado para a pasta em que o modelo trabalha.
set -euo pipefail

usage() { echo "uso: MODEL=<modelo> $0 <caso> com|sem" >&2; exit 2; }
[ $# -eq 2 ] && [ -n "${MODEL:-}" ] || usage
case "$2" in com|sem) ;; *) usage ;; esac

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CASE="$ROOT/tests/behavior/$1"
PROMPT="$CASE/${PROMPT:-prompt.md}"
[ -f "$PROMPT" ] || usage

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cp -R "$CASE/input/." "$WORK/"
cd "$WORK"
[ ! -f package.json ] || npm install --silent --no-audit --no-fund >/dev/null
git init -q .
printf 'node_modules/\n.claude/\n' > .gitignore
git add -A
git -c user.name=teste -c user.email=teste@example.com commit -q -m "estado inicial"

args=()
if [ "$2" = com ]; then
  QA_EXPERT_SOURCE="$ROOT" CLAUDE_CONFIG_DIR="$WORK/.claude" bash "$ROOT/install.sh" claude >/dev/null
  args=(--agent "$(sed -n 's/^agente: //p' "$CASE/gabarito.md")")
fi

claude -p --model "$MODEL" --setting-sources project --strict-mcp-config --no-session-persistence \
  --max-budget-usd 1 --allowedTools "Read Grep Glob Skill Bash(npx vitest *) Bash(git diff *) Bash(git log *)" \
  ${args[@]+"${args[@]}"} < "$PROMPT"

if [ -n "$(git status --porcelain)" ]; then
  printf '\n[run.sh] arquivos alterados pelo modelo:\n'
  git status --porcelain
fi
