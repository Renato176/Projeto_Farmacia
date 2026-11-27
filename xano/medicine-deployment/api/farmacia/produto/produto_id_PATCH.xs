// Serialize product edits with checkout stock reservations.
query "produto/{produto_id}" verb=PATCH {
  api_group = "Farmacia"
  auth = "user"

  input {
    text? tipo_medicamento?
    text? armazenamento?
    text? lista_controle?
    text? tipo_receita?
    text? observacoes_farmaceuticas?
    int produto_id
    text? nome?
    text? codigo_barras?
    decimal? preco?
    int? estoque_quantidade?
    int? estoque_esperado?
    text? imagem_url?
    int? categoria_id?
  }

  stack {
    function.run "Staff/authorize" {
      input = {user_id: $auth.id, admin: true}
    } as $staff_actor

    util.get_raw_input {
      encoding = "json"
      exclude_middleware = false
    } as $raw_input

    db.transaction {
      stack {
        db.add_or_edit pagamento_lock {
          field_name = "escopo"
          field_value = "estoque"
          data = {escopo: "estoque", updated_at: "now"}
        } as $lock

        db.get produto {
          field_name = "id"
          field_value = $input.produto_id
        } as $product

        db.query pagamento_checkout {
          where = $db.pagamento_checkout.estoque_reservado == true
          return = {type: "list"}
        } as $reserved_orders

        api.lambda {
          code = """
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
            return prepareStockEdit($var.raw_input,$var.product,$var.reserved_orders);
            """
          timeout = 5
        } as $edit

        precondition ($edit.ok) {
          error_type = "inputerror"
          error = $edit.message
        }

api.lambda {
  code = "const catalog = {\"tipo_medicamento\": {\"default\": \"nao_classificado\", \"filter\": \"Todos os tipos\", \"values\": {\"nao_classificado\": \"Tipo a conferir\", \"generico\": \"Genérico\", \"similar\": \"Similar\", \"referencia\": \"Referência\", \"outro\": \"Outro medicamento\", \"nao_medicamento\": \"Não é medicamento\"}}, \"armazenamento\": {\"default\": \"nao_informado\", \"filter\": \"Toda conservação\", \"values\": {\"nao_informado\": \"Conservação a conferir\", \"ambiente\": \"Temperatura ambiente\", \"refrigerado\": \"Geladeira\", \"congelado\": \"Congelado\"}}, \"lista_controle\": {\"default\": \"nao_informado\", \"filter\": \"Todas as listas\", \"values\": {\"nao_informado\": \"Controle a conferir\", \"nao_controlado\": \"Sem controle especial\", \"A1\": \"A1\", \"A2\": \"A2\", \"A3\": \"A3\", \"B1\": \"B1\", \"B2\": \"B2\", \"C1\": \"C1\", \"C2\": \"C2\", \"C3\": \"C3\", \"C4\": \"C4\", \"C5\": \"C5\", \"outro\": \"Outro controle especial\"}}, \"tipo_receita\": {\"default\": \"nao_informado\", \"filter\": \"Todas as receitas\", \"values\": {\"nao_informado\": \"Receita a conferir\", \"nao_se_aplica\": \"Não se aplica\", \"isento\": \"Isento de prescrição\", \"simples\": \"Receita simples\", \"retencao\": \"Receita com retenção\", \"controle_especial\": \"Controle especial · branca (2 vias)\", \"notificacao_a\": \"Notificação A · amarela\", \"notificacao_b\": \"Notificação B · azul\", \"notificacao_b2\": \"Notificação B2 · azul\", \"retinoides\": \"Notificação especial · retinoides\", \"talidomida\": \"Notificação especial · talidomida\", \"especial_outro\": \"Outro receituário especial\"}}};\nfunction validateMedicineClassification(input, existing, catalog) {\n  const fail = message => ({ok:false, message});\n  const data = {};\n  for (const [field, definition] of Object.entries(catalog)) {\n    const value = input[field] ?? existing[field] ?? definition.default;\n    if (typeof value !== 'string' || !Object.hasOwn(definition.values, value))\n      return fail('Confira o campo ' + field.replaceAll('_', ' ') + '.');\n    data[field] = value;\n  }\n  const notes = input.observacoes_farmaceuticas ?? existing.observacoes_farmaceuticas ?? '';\n  if (typeof notes !== 'string' || notes.trim().length > 500)\n    return fail('As observações farmacêuticas devem ter até 500 caracteres.');\n  data.observacoes_farmaceuticas = notes.trim();\n  const controlled = !['nao_informado', 'nao_controlado'].includes(data.lista_controle);\n  const special = ['controle_especial','notificacao_a','notificacao_b','notificacao_b2','retinoides','talidomida','especial_outro'];\n  if (controlled && ['nao_se_aplica','isento','simples','retencao'].includes(data.tipo_receita))\n    return fail('Confira o receituário especial deste medicamento controlado.');\n  if (data.lista_controle === 'nao_controlado' && special.includes(data.tipo_receita))\n    return fail('Um receituário de controle especial exige conferir a lista de controle.');\n  if (data.tipo_medicamento === 'nao_medicamento' && (controlled || !['nao_informado','nao_se_aplica'].includes(data.tipo_receita)))\n    return fail('Confira o tipo do produto antes de informar uma receita de medicamento.');\n  return {ok:true,data};\n}\n\nreturn validateMedicineClassification($var.raw_input,$var.product,catalog);"
  timeout = 5
} as $classification
precondition ($classification.ok) {
  error_type = "inputerror"
  error = $classification.message
}

        db.patch produto {
          field_name = "id"
          field_value = $input.produto_id
          data = $edit.data
        } as $model

        db.edit produto {
          field_name = "id"
          field_value = $model.id
          data = {atualizado_em: "now", tipo_medicamento: $classification.data.tipo_medicamento, armazenamento: $classification.data.armazenamento, lista_controle: $classification.data.lista_controle, tipo_receita: $classification.data.tipo_receita, observacoes_farmaceuticas: $classification.data.observacoes_farmaceuticas}
        } as $model
      }
    }
  }

  response = $model
  guid = "17tMltaG2fOU7ZRG28tKOxAgp9g"
}
