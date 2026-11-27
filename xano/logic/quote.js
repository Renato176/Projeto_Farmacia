function calculateQuote(input, products, customer) {
  const fail = message => ({ok:false, message});
  if (!Array.isArray(input.itens) || input.itens.length < 1 || input.itens.length > 100)
    return fail("Informe entre 1 e 100 produtos.");
  if (!["pix","credito","debito"].includes(input.forma_pagamento))
    return fail("Selecione PIX, crédito ou débito pela fatura.");
  if (input.cliente_id != null && (!customer || customer.id !== input.cliente_id))
    return fail("Cliente não encontrado.");
  if (input.forma_pagamento === "debito" && (!customer ||
      typeof customer.nome !== "string" || !customer.nome.trim() ||
      !/^\d{11}$/.test(String(customer.cpf ?? "").replace(/\D/g,""))))
    return fail("Selecione um cliente com nome e CPF para emitir a fatura de débito.");
  const seen = new Set();
  const items = [];
  let subtotal = 0;
  for (const item of input.itens) {
    if (!item || !Number.isSafeInteger(item.produto_id) || item.produto_id < 1 ||
        !Number.isSafeInteger(item.quantidade) || item.quantidade < 1 || item.quantidade > 100000)
      return fail("Produto ou quantidade inválidos.");
    if (seen.has(item.produto_id)) return fail("Não repita produtos no pedido.");
    seen.add(item.produto_id);
    const product = products.find(p => p.id === item.produto_id);
    if (!product || !Number.isSafeInteger(product.estoque_quantidade) ||
        product.estoque_quantidade < item.quantidade)
      return fail("Estoque insuficiente. Atualize o catálogo.");
    const value = String(product.preco);
    if (!/^\d+(\.\d{1,2})?$/.test(value)) return fail("Preço inválido no catálogo.");
    const [whole, fraction=""] = value.split(".");
    const cents = Number(whole)*100 + Number(fraction.padEnd(2,"0"));
    subtotal += cents*item.quantidade;
    if (!Number.isSafeInteger(subtotal) || subtotal > 100000000)
      return fail("Valor fora do limite desta integração.");
    items.push({produto_id:product.id, nome:product.nome, quantidade:item.quantidade,
      preco_unitario_centavos:cents, estoque_apos_reserva:product.estoque_quantidade-item.quantidade});
  }
  const discount = customer && customer.esta_registrado === true ? Math.floor((subtotal*14+50)/100) : 0;
  const total = subtotal-discount;
  if (total < 1) return fail("O total deve ser maior que zero.");
  return {ok:true, itens:items, subtotal_centavos:subtotal,
    desconto_centavos:discount, total_centavos:total};
}
