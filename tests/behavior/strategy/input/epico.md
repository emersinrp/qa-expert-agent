# Épico: cancelamento de pedido com reembolso

**Objetivo:** o cliente cancela o próprio pedido pelo site, sem falar com o atendimento.

- O botão "Cancelar pedido" aparece na página do pedido.
- Ao cancelar, o valor pago volta para o cliente pelo mesmo meio de pagamento (cartão ou Pix).
- O estoque dos itens é devolvido.
- O cliente recebe um e-mail de confirmação.
- O atendimento continua podendo cancelar pelo painel interno.

**Técnico:** API em Node.js, site em React com testes E2E em Playwright. O reembolso usa a API do
provedor de pagamento. O estoque é outro serviço, que recebe eventos por fila.
