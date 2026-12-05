# Unsigned curb is Unknown, not unrestricted

City and provincial bylaws prohibit parking where no sign covers the spot — within 3 m of a hydrant, 5 m of an intersection, on sidewalks, in front of ruelle entrances and bulb-outs. The sign inventory is published "à titre indicatif", 18% of its rows are planned/removed/archived, and several boroughs have not recorded an action in years. Absence of a panel in the data is therefore absence of evidence, not evidence that parking is unrestricted.

**Decision:** the app has exactly six statuses: **No stopping**, **No parking**, **Conditional**, **Time-limited**, **Allowed**, **Unknown**. A curb segment with no governing rule is **Unknown**. **Allowed** is reserved for segments where rules are known and none is active at the chosen instant. There is no "no posted restriction" status: the app never converts missing data into permission.

**Consequences:** much unsigned residential curb will read Unknown, and that is the intended answer. A positive answer appears only where a rule covers the stretch. The dataset records *why* a segment is Unknown (no pole nearby, unparsed panel text, geometry not matched, stale borough) so the details view can be specific without inventing a status. Coverage warnings remain per borough, separate from status.

**Rejected:** "no posted restriction" (implies absence of a rule from absence of data); "allowed" for unsigned curb (same error, stronger claim); per-borough downgrade of unsigned curb only (the merge makes it unconditional).
