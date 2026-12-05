# A curb segment is named by street, side and the block's cross streets

The road geometry has `NOM_VOIE` and `TYPE_F` on all 91,497 sides, and a `COTE` value on every one, but `COTE` is relative to the geometry rather than to the driver, there are no intersection names, and 38,217 sides (42%) have no address range. A card that falls back to civic numbers therefore fails on nearly half the city.

**Decision:** a curb segment is labelled **street + type + compass side + the block's bounding cross streets**, e.g. “Sainte-Catherine Ouest, côté nord, entre Peel et Metcalfe.” The pipeline derives the side from the geometry bearing and the two bounding intersections from the road topology. If only one end resolves, the label becomes “près de Peel”; if neither does, it falls back to street + side. A favourite may carry a user nickname, stored with the favourite and never with the segment. Reports use the label plus the segment id and coordinates.

**Consequences:** the pipeline gains a topology step, but it is the same geometry pass that projects poles onto sides. Labels are localized: “côté nord” in French, “north side” in English, with cross-street names taken from the source and not translated. On a curved or diagonal street the side is computed from the local bearing at the segment, not from a city-wide grid. Two segments on the same block and side share a label, which is correct: the map highlight and the sign detail distinguish them.

**Rejected:** address range as the primary label (missing on 42% of sides); street and side only (ambiguous on long blocks); coordinates in the card (precise but unreadable).
