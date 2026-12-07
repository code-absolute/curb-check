# A parked car is a curb segment plus an arrival time

A curb segment is one side of one street, so a parked car must resolve to a side, not a point. GPS is good to roughly 5–20 m in dense areas while a residential street is 10–20 m wide, so a raw point can snap to the opposite curb. A time-limited rule also needs a start: `P 2h` has no move-by without the time the driver arrived.

**Decision:** setting a parked car stores the **curb segment and the arrival time**. The segment is auto-selected as the nearest one, drawn highlighted on the map, and named on the parked-car card (street, side). One tap offers the other side of the street or a different segment. When two candidate segments lie within about 10 m, the card asks the driver to check the side rather than choosing silently. Arrival time defaults to now and is editable ("I parked 40 minutes ago").

**Consequences:** a wrong side produces a wrong rule and a wrong reminder, so the chosen side is always visible and correctable. If the selected segment has an Unknown status, the car can still be set but no reminder is scheduled and the card says why. Clearing the car is a single action and cancels any scheduled reminder. The parked car is not a live location: it never follows the device.

**Rejected:** mandatory manual selection (precision demanded at the worst moment); silent auto-selection (wrong whenever GPS crosses the street); storing only a point and recomputing (the target moves while the driver walks away).
