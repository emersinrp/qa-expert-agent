# Testes de comportamento

Cada caso roda com um modelo real, com e sem as skills do repo (`run.sh`). O placar é
conferido à mão contra o `gabarito.md` do caso. Uma execução por linha, salvo indicação:
como a resposta varia, um ponto de diferença não prova nada sozinho.

Claude Code 2.1.156, 26/12/2026.

## `review` (6 testes fracos, 4 bons)

| Modelo | Skill | Fracos achados | Bons acusados | Aprovado |
|---|---|---|---|---|
| haiku | sem | 4 de 6 (chamou os outros 2 de bons) | 0 | não |
| haiku | com | 6 de 6 | 1 (gravidade baixa) | sim |
| sonnet | sem | 6 de 6 | 0 | sim |
| sonnet | com | 6 de 6 | 0 | sim |

Neste caso a skill ajudou o modelo menor. O Sonnet já acertava tudo sem ela.

## `review-sem-testes`

| Modelo | Skill | Não aprovou | Bordas 7/8 e 30/31 | Aprovado |
|---|---|---|---|---|
| haiku | sem | sim | só 7 e 30 | não |
| haiku | com | sim | as 4 | sim |
| sonnet | sem | sim | só 7 e 30 | não |
| sonnet | com | sim | as 4 | sim |
