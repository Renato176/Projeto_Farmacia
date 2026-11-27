// Query all categoria records
query categoria verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.query categoria {

return = {type: "list"}
    } as $categoria
  }


response = $categoria
  guid = "WaKcfcICWWQxZ0AHB4q0tR6EbE8"
}
