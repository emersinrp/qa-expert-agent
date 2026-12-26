export function parcelar(total, vezes) {
  const parcela = Math.floor((total * 100) / vezes) / 100;
  return Array.from({ length: vezes }, () => parcela);
}
