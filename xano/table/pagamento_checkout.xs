// Pending checkout quotes and Asaas reconciliation state.
table pagamento_checkout {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    text idempotency_key
    int usuario_id { table = "user" }
    int? cliente_id? { table = "cliente" }
    text ambiente?="sandbox"
    text status?="preparing"
    text forma_pagamento
    json itens
    int subtotal_centavos
    int desconto_centavos?=0
    int total_centavos
    text? asaas_checkout_id?
    text? checkout_url?
    int? venda_id? { table = "venda" }
    timestamp? expires_at?
    timestamp? updated_at?
    bool estoque_reservado?=false
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "idempotency_key", op: "asc"}]}
    {type: "btree|unique", field: [{name: "asaas_checkout_id", op: "asc"}]}
    {type: "btree", field: [{name: "usuario_id", op: "asc"}, {name: "status", op: "asc"}]}
  ]
}
