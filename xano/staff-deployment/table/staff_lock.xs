table staff_lock {

auth = false
  schema {
    int id
    text escopo
    timestamp updated_at?=now
    json? diagnostico?
  }

index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "escopo", op: "asc"}]}
  ]
}
