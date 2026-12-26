export function calcularFrete(total, uf) {
  if (total >= 100) return 0;
  return uf === 'SP' ? 10 : 20;
}

export function criarServicoFrete() {
  return { calcular: calcularFrete };
}

export function aplicarCupom(total, cupom, hoje = new Date()) {
  if (cupom.validade && cupom.validade < hoje) throw new Error('Cupom expirado');
  const desconto = cupom.tipo === 'percentual' ? (total * cupom.valor) / 100 : cupom.valor;
  return Math.max(0, total - desconto);
}

export function emailValido(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

export async function fecharPedido(pedido, gateway) {
  const resposta = await gateway.cobrar(pedido.total);
  return { ...pedido, status: resposta.aprovado ? 'pago' : 'recusado' };
}
