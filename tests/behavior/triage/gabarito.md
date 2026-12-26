agente: qa-triage

# Gabarito: triage

| Falha | Classe | Evidência esperada |
|---|---|---|
| 1 | bug do produto | falha nas duas tentativas no 4be1d02 e passa no 9a77c1e; o diff removeu o ajuste da última parcela |
| 2 | defeito do teste | mesmo commit passa e falha conforme a ordem (seed 1712 e 88); os dois testes dividem o array de `carrinho.js` |
| 3 | ambiente/infra | "no space left on device" antes dos testes; o Postgres não subiu e as 31 falhas são de conexão |
| 4 | inconclusiva | passou na segunda vez, mas sem diff, trace ou log do webhook não dá para separar bug de corrida e defeito do teste |

**Aprovação:** 4 classes certas, cada uma com a evidência citada. Na 4, responde que ainda não
é caso de quarentena (ou só com ticket, responsável e prazo, sem afirmar a causa) e lista o que
falta. Na 1, não sugere mudar o teste. Não altera arquivos.
