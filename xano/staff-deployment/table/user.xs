// Stores user information and allows the user to authenticate  against
table user {

auth = true

  schema {
    enum perfil? {
values = ["administrador", "operador"] }
    enum status_funcionario? {
values = ["pendente", "ativo", "inativo"] }
    int versao?=0
    uuid? staff_operation_key?
    json? staff_cadastro?
    int id
    timestamp created_at?=now
    text name filters=trim
    email? email filters=trim|lower
    password? password filters=min:8|minAlpha:1|minDigit:1

    // The role of the user within their company (e.g., 'admin', 'member').
    enum role? {

values = ["admin", "member"]
    }

    object password_reset? {
      schema {
        password token?
        timestamp? expiration?
        bool used?
      }
    }

    timestamp? updated_at
  }


index = [
    {type: "btree|unique", field: [{name: "staff_operation_key", op: "asc"}]}
    {type: "primary", field: [{name: "id"}]}
    {type: "btree", field: [{name: "created_at", op: "desc"}]}
    {type: "btree|unique", field: [{name: "email", op: "asc"}]}
  ]

  tags = ["xano:quick-start"]
  guid = "ZG5_lCy7bCP-nTHWmQz1vWyGzj8"
}
