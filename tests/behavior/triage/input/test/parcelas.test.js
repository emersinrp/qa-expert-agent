import { expect, it } from 'vitest';
import { parcelar } from '../src/parcelas.js';

it('a soma das parcelas é igual ao total', () => {
  const centavos = parcelar(100, 3).reduce((soma, p) => soma + Math.round(p * 100), 0);
  expect(centavos).toBe(10000);
});
