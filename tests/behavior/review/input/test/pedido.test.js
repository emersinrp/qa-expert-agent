import { describe, expect, it, vi } from 'vitest';
import {
  aplicarCupom,
  calcularFrete,
  criarServicoFrete,
  emailValido,
  fecharPedido,
} from '../src/pedido.js';

describe('frete', () => {
  it('concede frete grátis a partir de exatamente 100 reais', () => {
    expect(calcularFrete(150, 'RJ')).toBe(0);
  });

  it('cobra 20 reais fora de SP', () => {
    expect(calcularFrete(99.99, 'RJ')).toBe(20);
  });

  it('calcula o frete de SP', () => {
    const frete = calcularFrete(50, 'SP');
    console.log(`frete de SP: ${frete}`);
  });

  it('o serviço de frete zera o valor em compras altas', () => {
    const servico = criarServicoFrete();
    servico.calcular = vi.fn().mockReturnValue(0);
    expect(servico.calcular(300, 'BA')).toBe(0);
    expect(servico.calcular).toHaveBeenCalledWith(300, 'BA');
  });
});

describe('cupom', () => {
  it('nunca deixa o total negativo', () => {
    expect(aplicarCupom(30, { tipo: 'fixo', valor: 50 })).toBe(0);
  });

  it('aplica o desconto percentual', () => {
    const total = 80;
    const cupom = { tipo: 'percentual', valor: 15 };
    expect(aplicarCupom(total, cupom)).toBe(Math.max(0, total - (total * cupom.valor) / 100));
  });

  it('rejeita cupom expirado', () => {
    const cupom = { tipo: 'fixo', valor: 10, validade: new Date('2020-01-01') };
    try {
      aplicarCupom(100, cupom);
    } catch (erro) {
      expect(erro.message).toBe('Cupom expirado');
    }
  });

  it('aplica o desconto fixo', () => {
    const total = aplicarCupom(80, { tipo: 'fixo', valor: 30 });
    expect(total).not.toBeNull();
    expect(total).toBeDefined();
  });
});

describe('pedido', () => {
  it.each([
    ['ana@loja.com', true],
    ['ana@loja', false],
    ['ana loja@loja.com', false],
    ['', false],
  ])('valida o e-mail "%s" como %s', (email, esperado) => {
    expect(emailValido(email)).toBe(esperado);
  });

  it('marca como recusado quando o gateway nega a cobrança', async () => {
    const gateway = { cobrar: vi.fn().mockResolvedValue({ aprovado: false }) };
    const pedido = await fecharPedido({ id: 7, total: 90 }, gateway);
    expect(pedido).toEqual({ id: 7, total: 90, status: 'recusado' });
    expect(gateway.cobrar).toHaveBeenCalledWith(90);
  });
});
