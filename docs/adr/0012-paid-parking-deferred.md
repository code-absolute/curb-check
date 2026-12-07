# Paid parking is out of scope for the first release

The Agence de mobilité durable publishes 20,317 paid on-street places with coordinates, hourly rates and regulation periods. The sign inventory labels paid parking on only about 290 panels. The two are different sources with different shapes, and neither is part of the first release.

**Decision:** the first release ingests no paid-parking data and shows no rate, meter or payment state. The six statuses are unchanged. A paid place can therefore read **Allowed**, and the app does not claim the spot is free: the standing disclaimer names paid parking, meters and rates as not covered, in the same list as temporary snow signage and uncovered boroughs. Payment, reservations and in-app purchases stay out of scope as the PRD says.

**Consequences:** the false positive is bounded and disclosed rather than modelled. No AMS dataset enters the pipeline, no second period engine is built, and the app size is unaffected. Revisiting this later means joining paid places to curb segments and adding a condition badge; the status vocabulary does not have to change.

**Rejected:** a badge from the ~290 paid sign panels (too sparse to be useful and still misses downtown); treating paid segments as Unknown (the spot is allowed, it just costs money); a full AMS integration in the first release (a second rule source and schedule model alongside the sign parser).
