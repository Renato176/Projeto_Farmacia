// Singleton row updated inside checkout transactions to serialize stock changes.
table pagamento_lock {
  auth = false
  schema {
    int id
    text escopo
    timestamp updated_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "escopo", op: "asc"}]}
  ]
}
