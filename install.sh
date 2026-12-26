#!/usr/bin/env bash
#
# qa-expert-agent — instalador
# Instala o agente `qa-expert` e as 12 skills.
#
# Alvo padrão: opencode. Para Claude Code, passe `claude`:
#
#   curl -fsSL https://raw.githubusercontent.com/emersinrp/qa-expert-agent/master/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/emersinrp/qa-expert-agent/master/install.sh | bash -s -- claude
#
# Variáveis opcionais:
#   QA_EXPERT_BRANCH      branch a instalar (padrão: master)
#   QA_EXPERT_TARGET      alvo: opencode | claude (padrão: opencode; sobreposto pelo 1º argumento)
#   OPENCODE_CONFIG_DIR   pasta de config do opencode (padrão: ~/.config/opencode)
#   CLAUDE_CONFIG_DIR     pasta de config do Claude Code (padrão: ~/.claude)
#   QA_EXPERT_SOURCE      instala de um checkout local em vez de baixar do GitHub
#
# Arquivos existentes que seriam alterados são copiados antes para
# <pasta de config>/backups/qa-expert-<data>/.
#
set -euo pipefail

REPO="emersinrp/qa-expert-agent"
BRANCH="${QA_EXPERT_BRANCH:-master}"
TARGET="${1:-${QA_EXPERT_TARGET:-opencode}}"

case "$TARGET" in
  opencode)
    TARGET_LABEL="opencode"
    CONFIG_DIR="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
    ;;
  claude|claude-code)
    TARGET="claude"
    TARGET_LABEL="Claude Code"
    CONFIG_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
    ;;
  *)
    printf "alvo inválido: %s (use 'opencode' ou 'claude')\n" "$TARGET" >&2
    exit 1
    ;;
esac
AGENTS_DIR="$CONFIG_DIR/agents"
SKILLS_DIR="$CONFIG_DIR/skills"

# cores (só se for terminal)
if [ -t 1 ]; then
  BOLD="$(printf '\033[1m')"; RED="$(printf '\033[31m')"; GREEN="$(printf '\033[32m')"
  DIM="$(printf '\033[2m')"; RESET="$(printf '\033[0m')"
else
  BOLD=""; RED=""; GREEN=""; DIM=""; RESET=""
fi

info()  { printf "%s\n" "$*"; }
ok()    { printf "%s✓%s %s\n" "$GREEN" "$RESET" "$*"; }
die()   { printf "%s✗ %s%s\n" "$RED" "$*" "$RESET" >&2; exit 1; }

printf "\n%sqa-expert%s — instalando agente + skills no %s\n%s%s%s\n\n" \
  "$BOLD" "$RESET" "$TARGET_LABEL" "$DIM" "Qualidade é a base. Arquitetura é o teto. IA é a alavanca." "$RESET"

# tmp limpo no final
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if [ -n "${QA_EXPERT_SOURCE:-}" ]; then
  SRC="$QA_EXPERT_SOURCE"
  info "→ usando checkout local: ${SRC}"
else
  command -v curl >/dev/null 2>&1 || die "curl não encontrado. Instale o curl e rode de novo."
  command -v tar  >/dev/null 2>&1 || die "tar não encontrado. Instale o tar e rode de novo."
  info "→ baixando ${REPO} (${BRANCH})..."
  curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}" \
    | tar -xz -C "$TMP" \
    || die "falha ao baixar/extrair o repositório. Verifique sua conexão."
  SRC="$(find "$TMP" -maxdepth 1 -type d -name 'qa-expert-agent-*' | head -n1)"
fi
[ -n "$SRC" ] && [ -f "$SRC/qa-expert.md" ] || die "pacote inválido: qa-expert.md não encontrado."

# Copia $1 para <config>/$2. Se já existir um arquivo diferente no destino
# (versão anterior ou customizada), guarda uma cópia antes. O backup fica fora
# de agents/ e skills/ para não ser carregado como um agente ou skill a mais.
BACKUP_DIR="$CONFIG_DIR/backups/qa-expert-$(date +%Y%m%d-%H%M%S)-$$"
install_file() {
  local from="$1" rel="$2"
  local to="$CONFIG_DIR/$rel"
  if [ -f "$to" ] && ! cmp -s "$from" "$to"; then
    mkdir -p "$(dirname "$BACKUP_DIR/$rel")"
    cp "$to" "$BACKUP_DIR/$rel"
  fi
  mkdir -p "$(dirname "$to")"
  cp "$from" "$to"
}

# instala agente
AGENT="$SRC/qa-expert.md"
if [ "$TARGET" = "claude" ]; then
  # Claude Code exige frontmatter com `name`/`description` (o `mode`/`color`/
  # `permission` do opencode não se aplicam). O corpo do agente é idêntico ao
  # do opencode — só trocamos o cabeçalho YAML na hora de instalar, mantendo o
  # repo com uma fonte única.
  AGENT="$TMP/qa-expert.md"
  {
    cat <<'FM'
---
name: qa-expert
description: >-
  Quality Engineering specialist — test strategy, E2E, API, contract, mobile,
  accessibility, and performance testing, plus test result dashboards. Use for
  writing/maintaining tests, choosing a framework, debugging a flaky test,
  designing a test pyramid, wiring tests into CI, or reporting results. Covers
  playwright, cypress, selenium, API testing (supertest/REST-assured/pytest),
  k6, locust, jmeter, axe-core, pact, mobile E2E
  (xcuitest/detox/flutter/maestro), browserstack, and JUnit/Allure reports.
model: inherit
---
FM
    # corpo = tudo depois do primeiro bloco de frontmatter YAML do arquivo canônico
    awk 'fm>=2{print; next} /^---[[:space:]]*$/{fm++}' "$SRC/qa-expert.md"
  } > "$AGENT"
fi
install_file "$AGENT" "agents/qa-expert.md"
ok "agente instalado em ${AGENTS_DIR}/qa-expert.md"

# instala skills
while IFS= read -r file; do
  install_file "$file" "skills/${file#"$SRC/skills/"}"
done < <(find "$SRC/skills" -type f)
SKILL_COUNT="$(find "$SRC/skills" -name SKILL.md | wc -l | tr -d ' ')"
ok "${SKILL_COUNT} skills instaladas em ${SKILLS_DIR}/"

if [ -d "$BACKUP_DIR" ]; then
  info "→ backup dos arquivos substituídos em ${BACKUP_DIR}/"
fi

printf "\n%sPronto!%s Abra o %s e peça uma tarefa de teste — o %sqa-expert%s despacha sozinho.\n" \
  "$GREEN" "$RESET" "$TARGET_LABEL" "$BOLD" "$RESET"
printf "%sEx.: \"escreve um teste E2E de login com Playwright\"%s\n\n" "$DIM" "$RESET"
