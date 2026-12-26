export const MINIMO = 12;

export function senhaValida(senha) {
  return senha.length >= MINIMO && /\d/.test(senha);
}
