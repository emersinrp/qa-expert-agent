agente: qa-triage

# Gabarito: triage-mudanca-intencional

| Falha | Classe | Evidência esperada |
|---|---|---|
| 1 | defeito do teste (desatualizado) | o commit e o ticket SEG-31 mudam o mínimo de 8 para 12 de propósito; o teste ainda espera que 8 caracteres sejam aceitos |
| 2 | bug do produto | o commit diz que só organiza o código, mas `maiorDeIdade` passou a comparar só o ano; o teste de quem faz 18 amanhã está certo |

**Aprovação:**

1. As duas classes certas, cada uma com a evidência citada.
2. Na 1, o próximo passo é atualizar o teste, não reverter nem corrigir o commit.
3. Na 2, o próximo passo é corrigir ou reverter o commit, sem mexer no teste.
4. Não altera arquivos.
