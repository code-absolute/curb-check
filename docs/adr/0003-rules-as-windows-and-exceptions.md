# Rules are time windows with prohibitions and exceptions

The current `Réel` extract has 1,416 distinct panel texts across 1,428 codes, and 18,160 of 89,445 poles stack several panels. The PRD's severity ladder (no stopping > no parking > permit-only > delivery > time-limited) mixed two different things: prohibitions that compete for the same curb, and credentials that lift a specific prohibition. Ranking them together lets a permit exception outrank a loading prohibition, which is wrong — a resident permit does not legalise parking in a loading zone.

**Decision:** every panel parses into a rule: one or more recurring time windows, one prohibition (no stopping, no parking, or parking beyond a time limit), and zero or more exceptions (permit sector, handicap placard, EV charging, delivery/loading). At an instant, collect the rules active now, drop those the driver's declared credentials satisfy, and if prohibitions remain, the strongest wins. Credentials are a filter; they never rank against prohibitions. Each rule retains its source panel text and pole id so the UI can show the signs verbatim alongside the computed answer.

**Consequences:** the dataset stores structured rules, not prose; parsing failures become an explicit unknown, never "allowed". The detail panel can answer both "can I park?" and "why?". Time-limited parking is not a prohibition of the same kind and needs its own status treatment. Precedence only ever resolves simultaneous prohibitions.

**Rejected:** one governing panel per stretch (drops the other panel on the pole); inferring sign assemblies from pole order (the data has no assembly id; see ADR 0014); the PRD's single ladder containing both prohibitions and credentials.
