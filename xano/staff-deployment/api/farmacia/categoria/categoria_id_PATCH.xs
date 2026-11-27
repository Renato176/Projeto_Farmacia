// Edit categoria record
query "categoria/{categoria_id}" verb=PATCH {

api_group = "Farmacia"

auth = "user"

  input {
    int categoria_id? filters=min:1
    dblink {
      table = "categoria"
    }
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    util.get_raw_input {

encoding = "json"

exclude_middleware = false
    } as $raw_input

    db.patch categoria {

field_name = "id"

field_value = $input.categoria_id

data = `$input|pick:($raw_input|keys)`|filter_null|filter_empty_text
    } as $categoria
  }


response = $categoria
  guid = "KXsDi3Rqft435Ig6EyEjrX13bs0"
}
