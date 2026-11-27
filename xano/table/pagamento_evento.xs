// Durable Asaas webhook inbox; unique event ID prevents duplicate processing.
table pagamento_evento {
  auth = false
  schema {
    int id
    timestamp created_at?=now
    text event_id
    text event_type
    text checkout_id
    text status?="received"
    json payload
    timestamp? processed_at?
    text? error_code?
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "event_id", op: "asc"}]}
    {type: "btree", field: [{name: "checkout_id", op: "asc"}]}
  ]
}
