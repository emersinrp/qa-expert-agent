import { expect, it } from 'vitest';
import { adicionar, total } from '../src/carrinho.js';

it('começa vazio', () => {
  expect(total()).toBe(0);
});

it('soma os itens', () => {
  adicionar(10);
  adicionar(20);
  expect(total()).toBe(30);
});
