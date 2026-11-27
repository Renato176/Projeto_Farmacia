// Delete categoria record.
query "categoria/{categoria_id}" verb=DELETE {

api_group = "Farmacia"

auth = "user"

  input {
    int categoria_id? filters=min:1
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    db.del categoria {

field_name = "id"

field_value = $input.categoria_id
    }
  }


response = null
  guid = "nOTXbNCIg4NIybaJFR60jk8Ne3M"
}
