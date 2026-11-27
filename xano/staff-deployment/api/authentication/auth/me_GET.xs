// Get the user record belonging to the authentication token
query "auth/me" verb=GET {

api_group = "Authentication"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    // Get the user record based on the auth ID
    db.get user {

field_name = "id"

field_value = $auth.id

output = ["id", "created_at", "name", "email", "role"]
    } as $user

    // Create an event log for get user record
    function.run "Quick Start/log_event" {

input = {
        user_id : $user.id
        action  : "get_auth_user"
        metadata: {user_id: $user.id}
      }
    } as $event_log
  }


response = $user
  tags = ["xano:quick-start"]
  guid = "5dz9Z-ij4kG3PbVKkw3V9-P_xSo"
}
