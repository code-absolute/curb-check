# Move-by is when permission ends, not when the next rule starts

A rule's window is the rule. `\P 9h–21h` prohibits parking between 9 and 21, so a car set at 19:00 is already restricted; there is no move-by, only a future "allowed from 21:00". A duration is the same shape: `P 2h 8h–22h` permits parking for up to two hours *inside* that window and imposes nothing outside it, so a car set at 21:00 never has to move — the window ends at 22:00 and the curb becomes unrestricted.

**Decision:** move-by is the earliest future instant at which the parked car's current permission ends. It is found by evaluating status along the boundary set — rule window starts and ends, date-range boundaries, and arrival + posted time limit — and taking the first instant that is not permissive. A rule window ending is not a move-by unless a prohibition becomes active at that same instant. If the car is already restricted, or the segment is Unknown, there is no move-by; the card gives the next permissive moment ("allowed from 21:00") or says the data is insufficient.

**Consequences:** the parked-car card has two different forward answers — "move by X" when permitted with a restriction coming, and "allowed from X" when restricted — both from the same timeline evaluation. Posted time limits are measured from arrival and only while their rule is active. Simulating forward across a window boundary is mandatory; taking `min(next rule start, arrival + limit)` without checking the window is wrong and was the first version of this decision.

**Rejected:** move-by = next rule activation (warns at the wrong time, or never for durations); move-by = next boundary of any kind (tells drivers to move as a restriction lifts).
