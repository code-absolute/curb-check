# Telemetry is Firebase Analytics and Crashlytics, under a fixed event schema

The PRD measures success by cars parked, notifications set, and the fired / cleared / failed breakdown, and schedules Crashlytics as the first milestone. The prototype has no Firebase at all. The app holds a permit number, a parked segment and an arrival time on-device, so telemetry is the one place where those values could leak.

**Decision:** the first release ships **Firebase Analytics and Crashlytics**. Analytics uses a fixed, versioned event schema: counts and coarse outcomes only. It never sends coordinates, a permit number, a free-text note, a saved segment or a device contact. Crash reports carry stack traces and app state, not user data. The PRD's “no backend” is reworded to “no backend we operate for data delivery”; a managed telemetry SDK is not a data backend.

**Consequences:** a privacy policy and the app-store data disclosures are required, along with any consent the platform or Quebec law demands. Analytics can be disabled without affecting status or reminders. Event names and properties are reviewed like an API: adding a property that could identify a person is a schema change, not an implementation detail. The permit number and parked-car location never enter an event.

**Rejected:** Crashlytics only with local counters (the primary metrics become unmeasurable during the beta); no Firebase (no crash visibility in a first release); deferring Analytics until after beta (the metrics matter most while the reminder flow is being validated).
