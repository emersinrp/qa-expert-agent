export function maiorDeIdade(nascimento, hoje) {
  return hoje.getUTCFullYear() - nascimento.getUTCFullYear() >= 18;
}
