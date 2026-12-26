import { expect, test } from 'vitest';
import { maiorDeIdade } from '../src/idade.js';

const hoje = new Date('2026-12-22T00:00:00Z');

test('quem faz 18 hoje é maior de idade', () => {
  expect(maiorDeIdade(new Date('2008-12-22T00:00:00Z'), hoje)).toBe(true);
});

test('quem faz 18 amanhã ainda é menor de idade', () => {
  expect(maiorDeIdade(new Date('2008-12-23T00:00:00Z'), hoje)).toBe(false);
});
