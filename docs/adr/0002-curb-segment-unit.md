# A curb segment is bounded by signs, not by address ranges

The city's road geometry is cut into address-range fragments (91,497 of them). The sign inventory is laid out by poles and arrows (the 2026-12-04 extract has 145,334 rows, 118,971 of them `Réel`, on 89,445 poles; 18,160 poles carry more than one panel and 47,581 panels are directional). The two grids do not align, so attaching signs to their nearest address-range fragment makes one fragment inherit rules that govern adjacent stretches of curb.

**Decision:** the unit CurbCheck reports on is a *curb segment*: one side of one street, between two consecutive sign poles or an intersection. The pipeline projects poles onto the correct side, orders them along the polyline, cuts the side into sign-governed stretches, and applies arrow direction. Road fragments are only building material. Stretches the pipeline cannot resolve are emitted as an explicit unknown, never merged into a neighbour.

**Consequences:** the dataset stores curb segments, not city geometry. Sign-to-stretch matching becomes the highest-risk, highest-value part of the pipeline and must be inspectable. The detail panel can honestly describe one uninterrupted rule set along one piece of curb.

**Rejected:** address-range fragments as the reporting unit (wrong status near every sign boundary); sign panels as the unit (hands interpretation back to the driver).

**Arrow direction:** `FLECHE_PAN` has no published enumeration, so the mapping from `2`/`3` to a side is established by field calibration before release; untested codes stay Unknown. See ADR 0013.
