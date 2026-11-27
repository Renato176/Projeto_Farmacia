table configuracao_loja {

auth = false
  schema {
    int id
    text chave
    text nome_exibicao filters=trim
    text telefone? filters=trim
    text endereco? filters=trim
    int versao?=1
    timestamp updated_at?=now
  }

index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "chave", op: "asc"}]}
  ]
}
