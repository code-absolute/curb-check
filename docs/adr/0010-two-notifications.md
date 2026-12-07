# Two notifications per parked car, and the move-now alert carries the confirm action

A lead reminder alone is fragile: it can be missed, it can arrive while the driver is still at the car, or its moment can already have passed when the car is set. The moment of truth is move-by itself, and the driver needs a way to say "done" without opening the app.

**Decision:** a parked car schedules up to two local notifications:

1. **Lead reminder** at `move-by − lead`, only when that instant is in the future and a lead time is configured.
2. **Move-now alert** at `move-by`, always.

Both carry an **"I moved my car"** action that clears the parked car and cancels any other pending notification, without opening the app. Clearing or updating the car cancels everything pending. There is at most one lead reminder and one move-now alert per parked car, and no repeat if the alert is ignored. If notification permission is denied, the parked-car card is the fallback and the car can still be set.

**Consequences:** each scheduled notification counts separately in the "notifications set/fired" metrics; a car cleared through the action counts as cleared, never failed. The move-now alert still fires when the lead reminder was unschedulable, so the moment of truth is never silent. This requires platform work that functions with the app closed — Android notification actions via a broadcast receiver, iOS `UNNotificationAction` — including cancelling a pending alert from the action handler.
