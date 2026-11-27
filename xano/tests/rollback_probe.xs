// HOMOLOGATION ONLY: run as a temporary unpublished draft, then restore endpoint.
// This fixture-specific probe must NEVER be published or used with real products.
query "produto/{produto_id}" verb=DELETE {
  api_group = "Farmacia"
  auth = "user"
  input { int produto_id }
  stack {
    precondition ($input.produto_id == 19) {
      error_type = "inputerror"
      error = "Somente fixture 19."
    }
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
        precondition ($product.nome == "HOMOLOGACAO Sandbox protecao CRUD" && $product.estoque_quantidade == 1) {
          error_type = "inputerror"
          error = "Fixture inválida ou reservada."
        }
        db.add pagamento_checkout {
          data = {
            idempotency_key: "bef832aa-9027-4fe1-bae3-1888dab1690f"
            usuario_id: $auth.id
            ambiente: "sandbox"
            status: "creating"
            forma_pagamento: "credito"
            itens: [{produto_id: 19, quantidade: 1, preco_unitario_centavos: 1000}]
            subtotal_centavos: 1000
            desconto_centavos: 0
            total_centavos: 1000
            estoque_reservado: true
          }
        } as $probe_checkout
        db.edit produto {
          field_name = "id"
          field_value = $input.produto_id
          data = {estoque_quantidade: 0}
        } as $reserved_product
        db.add venda {
          data = {usuario_id: $auth.id, valor_total: 10, desconto_aplicado: false, forma_pagamento: "credito", criado_em: "now", atualizado_em: "now"}
        } as $probe_sale
        db.add item_venda {
          data = {venda_id: $probe_sale.id, produto_id: 19, quantidade: 1, preco_unitario: 10, criado_em: "now"}
        } as $probe_item
        precondition (false) {
          error_type = "inputerror"
          error = "ROLLBACK_HOMOLOGACAO_ESPERADO"
        }
      }
    }
  }
  response = null
}
