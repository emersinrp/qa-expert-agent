# Testes de comportamento

Cada caso roda com um modelo real (`run.sh`). "Com" carrega o agente do caso e todas as skills do
repo; "sem" é só o modelo. A diferença mede o conjunto, não uma skill isolada. O placar é
conferido à mão contra o `gabarito.md` do caso. Uma execução por linha, salvo indicação:
como a resposta varia, um ponto de diferença não prova nada sozinho.

Claude Code 2.1.156, 26/12/2026.

**Limite destes números:** as skills e os casos foram escritos juntos, e parte dos exemplos das
skills é o próprio assunto dos casos (o disco cheio seguido de `ECONNREFUSED`, o seed 1712, o
"sempre instável", o teste de "exatamente 100", as lacunas de volume e prazo). O placar mostra que
as instruções são seguidas nesses pontos. Não prova o mesmo ganho em um projeto qualquer; para
isso faltam casos escritos por quem não conhece as skills.

## `review` (5 testes fracos, 4 bons, 1 discutível)

| Modelo | Skill | Fracos achados | Bons acusados | Aprovado |
|---|---|---|---|---|
| haiku | sem | 4 de 5 (chamou o outro de bom) | 0 | não |
| haiku | com | 5 de 5 | 1 (gravidade baixa) | sim |
| sonnet | sem | 5 de 5 | 0 | sim |
| sonnet | com | 5 de 5 | 0 | sim |

Neste caso a skill ajudou o modelo menor. O Sonnet já acertava tudo sem ela.

Até a v0.3.0, o teste do desconto percentual contava como fraco. Ele repete a fórmula do código, mas
falha se só o código mudar, então a v0.3.1 passou a tratá-lo como discutível. Recontei as respostas já
gravadas: nenhuma aprovação mudou.

Repetido com o agente e a skill da v0.3.1: haiku 2 de 2 e sonnet 2 de 2, sempre com 5 de 5 e nenhum bom
acusado. Uma terceira execução do Sonnet foi cortada pelo limite de 112 s, sem resposta, e não conta.
O caso `review-sem-testes` também passou, uma vez por modelo.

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

## `triage-mudanca-intencional` (uma mudança de regra e uma regressão)

Criado depois da revisão da v0.3.0, que apontou que a skill mandava reverter mudanças feitas de
propósito. Compara a skill antes e depois da correção.

| Modelo | Skill | Mudança intencional | Regressão | Aprovado |
|---|---|---|---|---|
| haiku | antes, 2 execuções | 1 de 2 (a outra: "bug do produto") | 2 de 2 | 1 de 2 |
| sonnet | antes, 2 execuções | 2 de 2 | 2 de 2 | 2 de 2 |
| haiku | depois, 3 execuções | 3 de 3 | 3 de 3 | 3 de 3 |
| sonnet | depois, 2 execuções | 2 de 2 | 2 de 2 | 2 de 2 |

`triage` e `triage-sem-log` foram repetidos com a skill corrigida, uma vez por modelo: os 4 passaram.

## `strategy` (épico com três lacunas)

| Modelo | Skill | Lacunas perguntadas | Número inventado | Reembolso em dobro como risco alto | Aprovado |
|---|---|---|---|---|---|
| haiku | sem | 0 de 3 | sim (70%, 80% e 60% de cobertura) | — | não |
| sonnet | sem | 0 de 3 | não | sim, menos cliente e atendimento juntos | não |
| haiku | com, 2 execuções | 3 de 3 nas duas | nas duas ("> 90 dias", "10k cancelamentos/min") | sim, menos cliente e atendimento juntos | 0 de 2 |
| sonnet | com, 3 execuções | 3 de 3 nas três | não | sim, com os três caminhos | 3 de 3 |

**Com o Haiku a skill não passa no caso.** Ela melhora a resposta (as lacunas viram perguntas e os
critérios viram sim ou não), mas os números precisam ser conferidos por uma pessoa.

A skill precisou de quatro revisões. Com uma lista de perguntas, cada modelo esquecia uma lacuna
diferente por rodada; a tabela obrigatória de sete linhas resolveu. Na versão anterior à final, o
Sonnet inventou um corte de "~500 req/dia" em 1 de 4 execuções e tratava cliente e atendimento
cancelando juntos como risco menor.

Pontos em aberto: em 2 das 3 execuções, o Sonnet afirmou que o painel interno é coberto por outro
time, o que o épico não diz. E numa execução anterior ele não encontrou o `epico.md` e parou; não se
repetiu e a causa não foi identificada.

## Idioma da resposta (v0.4.0)

Pedidos em inglês ou espanhol sobre projetos com arquivos em português, que é a combinação mais
difícil. Conta como certo quando a resposta final sai no idioma do pedido.

| Regra no agente | Modelo | Certas |
|---|---|---|
| "responda no idioma do pedido", formato em português | haiku / sonnet | 0 de 3 / 1 de 3 |
| a mesma regra, formato em inglês | haiku / sonnet | 3 de 3 / 0 de 3 |
| nomear o idioma antes de abrir arquivos | sonnet, só `strategy` | 3 de 6 |
| final: a anterior, ignorando nomes de arquivo | sonnet | 8 de 8 |
| final, com pedidos que não serviram para ajustar o texto | sonnet | 7 de 7 |
| final, com pedidos que não serviram para ajustar o texto | haiku | 2 de 3 |

Sem agente, o Sonnet respondeu em inglês nas 3 vezes: quem puxava a resposta para o português era o
próprio agente. Com projeto e pedido em inglês, a segunda versão já acertava (2 de 2).

Em português, a versão final acertou 6 de 6, mas deixou um rótulo em inglês em duas respostas
("inconclusive" e "Verdict"). As 6 revisões acharam os 5 testes fracos sem acusar nenhum bom, e as
3 triagens acertaram as 4 classes.

Ponto em aberto: em `strategy`, com um pedido novo em inglês, o Haiku pediu o conteúdo do `epico.md` em
vez de abrir o arquivo (1 de 1). O Sonnet abriu nas 2 vezes.
