import { expect, test } from 'vitest';
import { senhaValida } from '../src/senha.js';

test('aceita senha com o tamanho mínimo', () => {
  expect(senhaValida('abcdefg1')).toBe(true);
});

test('recusa senha sem número', () => {
  expect(senhaValida('abcdefghijklm')).toBe(false);
});
