// Pull all event logs for the authenticated user
query "logs/user/my_events" verb=GET {

api_group = "Event Logs"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    // Retrieve event logs for the authenticated user
    db.query event_log {

where = $db.event_log.user_id == $auth.id

return = {type: "list"}

output = ["id", "created_at", "user_id", "action"]
    } as $user_events
  }


response = $user_events
  tags = ["xano:quick-start"]
  guid = "2EGS2N3ktgTu78hZ9JgeJD_MGf4"
}
