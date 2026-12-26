const itens = [];

export const adicionar = (preco) => itens.push(preco);
export const total = () => itens.reduce((soma, preco) => soma + preco, 0);
export const esvaziar = () => itens.splice(0);
