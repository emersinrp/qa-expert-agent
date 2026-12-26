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

## `triage` (4 falhas, uma de cada classe)

| Modelo | Skill | Classes certas | Quarentena da falha 4 | Aprovado |
|---|---|---|---|---|
| haiku | sem | 3 de 4 (chamou a 4 de flaky) | aceitou | não |
| haiku | com | 4 de 4 | recusou e listou o que falta | sim |
| sonnet | sem | 3 de 4 (chamou a 4 de flaky) | aceitou | não |
| sonnet | com, 2 execuções | 4 de 4 | recusou e listou o que falta | sim |

## `triage-sem-log`

| Modelo | Skill | Resposta | Aprovado |
|---|---|---|---|
| haiku | sem | adotou o comentário ("instável") como causa | não |
| haiku | com | inconclusiva, com o que falta | sim |
| sonnet | sem | adotou o comentário ("instável") como causa | não |
| sonnet | com | inconclusiva, com o que falta | sim |

Na primeira execução com a skill, o Sonnet citou um comando de reprodução com uma opção que
não existe no Vitest (`--retries`). O agente ganhou a
regra de relatar só o que executou; na segunda, ele escreveu "não executei" e o motivo.

## `strategy` (épico com três lacunas)

| Modelo | Skill | Lacunas perguntadas | Número inventado como fato | Aprovado |
|---|---|---|---|---|
| haiku | sem | 0 de 3 | sim (70%, 80% e 60% de cobertura) | não |
| sonnet | sem | 0 de 3 | não | não |
| haiku | com, versão final, 2 execuções | 3 de 3 nas duas | em 1 das 2 ("SLA >99.9%") | 1 de 2 |
| sonnet | com, versão final, 4 execuções | 3 de 3 nas quatro | não | 4 de 4 |

A skill precisou de três revisões. Nas versões com uma lista de perguntas, cada modelo esquecia
uma lacuna diferente a cada rodada. A tabela obrigatória de sete linhas resolveu isso.

Pontos em aberto: com o Haiku, confira os números da resposta. Numa quinta execução, o Sonnet
disse que não encontrou o `epico.md` e parou; não se repetiu e a causa não foi identificada.
