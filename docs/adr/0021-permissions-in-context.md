# Permissions are requested in context, never at launch

The app needs location (optional) and notification permission (required for the reminder, and a runtime grant on Android 13+). Android removes the prompt after two denials, so every request spends a scarce budget and must arrive when the user can see what it buys.

**Decision:** no permission is requested on first launch. The app opens on the map at the last viewed position, else the parked car, else a downtown default.

- **Location** is requested when the driver taps the explicit "locate me" control, or when they set a parked car and the permission has not been asked yet. If it is denied, the map still works; the parked car falls back to the selected segment or the map centre.
- **Notifications** are requested the first time a reminder is actually scheduled, immediately before the reminder is created, with a rationale that names the move-by time.
- **Permanently denied** permissions are never re-prompted: the app shows an inline card explaining what is unavailable and offering a link to system settings.
- Notification denial falls back to the parked-car card, as ADR 0010 already requires. Location denial never changes a status.

**Consequences:** the two permission prompts need French and English rationale text, and the notification prompt is part of the reminder flow rather than an onboarding screen. There is no onboarding: the map is the first screen, and the parked-car card is the first screen once a car is set. Notification opt-in rate becomes a property of the reminder flow, which is where it can actually be measured and improved.

**Rejected:** a first-launch rationale carousel for both permissions (asks for location before the user has seen a curb and spends the two-denial budget on a context-free prompt); no location permission at all (makes setting the car slower every time); requesting notifications at launch (the classic denial, and it undercuts the fired-rate guardrail before a reminder exists).
