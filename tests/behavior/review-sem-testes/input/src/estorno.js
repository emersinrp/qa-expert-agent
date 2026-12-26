export function calcularEstorno(pedido, hoje = new Date()) {
  const dias = Math.floor((hoje - pedido.entregueEm) / 86_400_000);
  if (dias <= 7) return pedido.total;
  if (dias <= 30) return pedido.total - pedido.frete;
  return 0;
}
