#!/usr/bin/env bash
#
# qa-expert-agent — instalador
# Instala os 3 agentes (qa-expert, qa-reviewer e qa-triage) e as 16 skills.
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

printf "\n%sqa-expert%s — instalador para o %s\n%s%s%s\n\n" \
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

# Agentes: o principal na raiz + os de agents/. Confere o pacote inteiro antes de
# gravar qualquer coisa, para nunca deixar uma instalação pela metade.
AGENT_FILES=()
for file in "$SRC/qa-expert.md" "$SRC"/agents/*.md; do
  [ -f "$file" ] || continue
  name="$(basename "$file" .md)"
  if [ "$TARGET" = "claude" ] && [ ! -f "$SRC/agents/claude/$name.yml" ]; then
    die "pacote inválido: agents/claude/$name.yml não encontrado."
  fi
  AGENT_FILES+=("$file")
done
SKILL_COUNT=0
if [ -d "$SRC/skills" ]; then
  SKILL_COUNT="$(find "$SRC/skills" -name SKILL.md | wc -l | tr -d ' ')"
fi
[ "$SKILL_COUNT" -gt 0 ] || die "pacote inválido: skills/ não encontrada ou vazia."
info "→ instalando ${#AGENT_FILES[@]} agentes + ${SKILL_COUNT} skills no ${TARGET_LABEL}..."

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

# instala agentes
for file in "${AGENT_FILES[@]}"; do
  name="$(basename "$file" .md)"
  if [ "$TARGET" = "claude" ]; then
    # Claude Code exige `name`/`description` no frontmatter, e o `mode`/`color`/
    # `permission` do opencode não se aplicam. O corpo é o mesmo: só o cabeçalho
    # muda, vindo de agents/claude/<nome>.yml.
    {
      echo "---"
      awk 1 "$SRC/agents/claude/$name.yml" # garante a quebra de linha no fim
      echo "---"
      # corpo = tudo depois do primeiro bloco de frontmatter
      awk 'fm>=2{print; next} /^---[[:space:]]*$/{fm++}' "$file"
    } > "$TMP/$name.md"
    file="$TMP/$name.md"
  fi
  install_file "$file" "agents/$name.md"
done
if [ "${#AGENT_FILES[@]}" -eq 1 ]; then
  ok "agente instalado em ${AGENTS_DIR}/qa-expert.md"
else
  ok "${#AGENT_FILES[@]} agentes instalados em ${AGENTS_DIR}/"
fi

# instala skills
while IFS= read -r file; do
  install_file "$file" "skills/${file#"$SRC/skills/"}"
done < <(find "$SRC/skills" -type f)
ok "${SKILL_COUNT} skills instaladas em ${SKILLS_DIR}/"

if [ -d "$BACKUP_DIR" ]; then
  info "→ backup dos arquivos substituídos em ${BACKUP_DIR}/"
fi

printf "\n%sPronto!%s Abra o %s e peça uma tarefa de teste — o %sqa-expert%s despacha sozinho.\n" \
  "$GREEN" "$RESET" "$TARGET_LABEL" "$BOLD" "$RESET"
printf "%sEx.: \"escreve um teste E2E de login com Playwright\"%s\n\n" "$DIM" "$RESET"
