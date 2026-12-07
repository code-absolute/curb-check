# CurbCheck

CurbCheck tells a driver whether the stretch of curb they are looking at is legal to park on right now, and when that answer next changes.

## Data

**Sign inventory**:
The City of Montreal's published list of parking sign panels: one row per panel, each carrying a rule code, an arrow, a pole id and coordinates. Only panels in the `Réel` state belong to it; the export also carries planned, removed and archived panels.
_Avoid_: signs data, CSV, dataset

**Sign pole**:
The physical post that carries one or more sign panels.
_Avoid_: sign (when you mean the post)

**Sign panel**:
One physical sign face. A pole can carry several panels, each with its own rule and arrow.
_Avoid_: sign, sign row

**Dataset**:
The compact, read-only artifact the pipeline derives from the open-data exports and ships inside the app.
_Avoid_: database, cache, data files

**Pipeline**:
The local, versioned tool that turns open-data exports into the dataset. Not shipped to users.
_Avoid_: backend, service, ETL

**Rule**:
The structured meaning of one panel text: a prohibition, the time windows it is active in, and the exceptions that lift it. The 1,530 distinct panel texts map to 1,530 rules.
_Avoid_: schedule, restriction string

**Prohibition**:
What a rule forbids while active: no stopping, no parking, or parking beyond a time limit.
_Avoid_: restriction, ban

**Exception**:
A credential or condition that lifts one rule for one driver — permit, handicap placard, EV charging, loading. Never ranks against a prohibition.
_Avoid_: exemption tier, permit-only rule

**Credential**:
Something the driver declares in settings — permit number, handicap placard, EV — that can lift a rule naming it.
_Avoid_: profile, exemption

**Condition**:
A requirement in a rule that the app cannot verify: charging, loading, or which sector a permit actually covers. Always displayed, never asserted as met.
_Avoid_: exception (when you mean something the app cannot check)

**Conditional**:
The status of a curb segment that is allowed only if a declared credential actually covers it.
_Avoid_: probably legal, likely allowed

**Status**:
The computed answer for a curb segment at an instant: no stopping, no parking, conditional, time-limited, allowed, or unknown.
_Avoid_: legality, verdict, colour

**Coverage notice**:
A caveat shown with a status because the dataset cannot speak to part of the street or time — snow-removal signage, stale borough data, unparsed panels. It never changes the status.
_Avoid_: warning, disclaimer (for data-specific gaps)

**Parked car**:
The curb segment and arrival time a driver records to get a reminder. Not a vehicle and not a live location.
_Avoid_: session, spot

**Move-by**:
The earliest instant at which a parked car must move because its current permission ends.
_Avoid_: deadline, expiry, next change

**Reminder**:
A local notification tied to a parked car: a lead reminder before move-by and a move-now alert at move-by, both offering to confirm the car moved.
_Avoid_: alarm, push, scheduled event

**Time window**:
The recurring period during which a rule is active.
_Avoid_: schedule, hours

**Date range**:
The annual period a rule is limited to, stored as month and day boundaries without a year and applied to every year, e.g. April 1 to December 1.
_Avoid_: season, year, validity period

## Model

**Curb segment**:
One side of one street, between two consecutive sign poles or an intersection, governed by a single set of rules. The smallest unit CurbCheck reports status for.
_Avoid_: street segment, curb stretch, block, spot

**Road segment**:
An address-range fragment of one side of a street in the city's road geometry. Building material for curb segments, not a product unit.
_Avoid_: street segment, geobase feature
