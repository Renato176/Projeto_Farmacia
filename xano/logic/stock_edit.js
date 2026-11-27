function prepareStockEdit(input, product, orders) {
  const fail = message => ({ok:false,message});
  if (!product) return fail("Produto não encontrado.");
  const data = {};
  for (const name of ["nome","codigo_barras"]) {
    if (input[name] != null) {
      if (typeof input[name] !== "string" || !input[name].trim()) return fail("Nome e código são obrigatórios.");
      data[name] = input[name].trim();
    }
  }
  if (input.preco != null) {
    if (!Number.isFinite(input.preco) || input.preco < 0 || Math.abs(input.preco*100-Math.round(input.preco*100))>0.00001)
      return fail("Informe um preço válido em centavos.");
    data.preco = input.preco;
  }
  if (input.estoque_quantidade != null) {
    if (!Number.isSafeInteger(input.estoque_quantidade) || input.estoque_quantidade < 0)
      return fail("Estoque inválido.");
    if (!Number.isSafeInteger(input.estoque_esperado) || input.estoque_esperado !== product.estoque_quantidade)
      return fail("O estoque mudou durante a edição. Atualize o produto antes de salvar.");
    const reserved = orders.some(order => order.estoque_reservado === true && Array.isArray(order.itens) &&
      order.itens.some(item => item.produto_id === product.id));
    if (reserved && input.estoque_quantidade !== product.estoque_quantidade)
      return fail("Há reserva de pagamento neste produto. Concilie os pedidos antes de alterar a quantidade.");
    data.estoque_quantidade = input.estoque_quantidade;
  }
  if (input.imagem_url != null) {
    if (typeof input.imagem_url !== "string") return fail("URL da imagem inválida.");
    if (input.imagem_url && !/^https?:\/\/[^\s]+$/.test(input.imagem_url)) return fail("URL da imagem inválida.");
    data.imagem_url = input.imagem_url;
  }
  if (input.categoria_id != null && (!Number.isSafeInteger(input.categoria_id) || input.categoria_id < 1))
    return fail("Categoria inválida.");
  if (Object.hasOwn(input,"categoria_id")) data.categoria_id = input.categoria_id ?? null;
  return {ok:true,data};
}
module.exports = {prepareStockEdit};
