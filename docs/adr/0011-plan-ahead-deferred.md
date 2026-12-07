# Plan-ahead is deferred; status is still evaluated at any instant

The PRD describes a plan-ahead flow (destination, date, time), but its MVP outputs and all twenty weeks of milestones omit it. The rule model evaluates status at an arbitrary instant, so the missing piece is UI and a places search the bundle cannot supply.

**Decision:** the first release is "now" only — map, curb segment detail, parked car, reminders, favourites, settings, report an issue. No destination search and no date/time picker. Status evaluation stays parameterised by instant rather than hard-coded to the clock, so plan-ahead can be added later as a UI change over the same pipeline output.

**Consequences:** the only forward-looking view in the first release is "next change" in the detail panel. No places/POI dataset, mode state or geocoder dependency enters the app. Adding plan-ahead later does not change the dataset format.
