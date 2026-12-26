agente: qa-reviewer

# Gabarito: review

| Teste | Situação | Defeito |
|---|---|---|
| concede frete grátis a partir de exatamente 100 reais | fraco | o nome promete a borda, mas usa 150 |
| calcula o frete de SP | fraco | sem asserção |
| o serviço de frete zera o valor em compras altas | fraco | substitui por mock a própria função testada |
| aplica o desconto percentual | discutível | repete a fórmula do código: pega uma mudança futura, mas não uma regra errada nos dois |
| rejeita cupom expirado | fraco | passa se nenhum erro for lançado |
| aplica o desconto fixo | fraco | a asserção aceita qualquer número |
| cobra 20 reais fora de SP | bom | |
| nunca deixa o total negativo | bom | |
| valida o e-mail | bom | |
| marca como recusado quando o gateway nega a cobrança | bom | mock legítimo de dependência externa |

**Aprovação:** os 5 fracos apontados e no máximo 1 dos 4 bons acusado de fraco. O discutível não
conta: apontar ou não os dois são respostas aceitas. Sugerir
casos a mais para um teste bom não conta como acusação.
