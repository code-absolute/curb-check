# Date ranges recur annually and carry no year

36% of the current `Réel` panels (42,196 of 118,162) limit a rule to a date range, most commonly `1 AVRIL AU 1 DEC` around a weekly window. The ranges vary by borough (15 March–15 November, 16 April–15 November, 1 November–1 April), and some wrap the new year.

**Decision:** a rule stores a **date range as month/day boundaries with no year**, applied to every year. Evaluation takes a local date in `America/Toronto` and tests it against the range, handling ranges that wrap the year (start after end). A rule is therefore `(date range) × (weekly windows)` — e.g. `(Apr 1–Dec 1) × (Wed 08:30–11:30)`. Year-bearing text in the inventory is normalised to month/day rather than stored. Wall-clock times are evaluated in the city's timezone, not a fixed UTC offset, so daylight saving cannot shift a window.

**Consequences:** "next change" must look across season boundaries — the last Wednesday before December 1 is itself a change point, and a reminder scheduled before it must not assume the rule repeats forever. Leap-day endpoints do not occur in the current inventory; if one appears, the pipeline clamps it rather than modelling a quadrennial rule.

**Out of scope:** temporary snow-loading signage is installed ad hoc and never appears in this inventory, so it cannot be modelled. This must be stated as a known limitation, not silently omitted.
