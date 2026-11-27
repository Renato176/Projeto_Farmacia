// Query all venda records
query venda verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.query venda {

return = {type: "list"}
    } as $model
  }


response = $model
  guid = "OLP5w7LqpPd5ommINV2w50qrH7c"
}
