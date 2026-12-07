# A declared permit produces a conditional answer, never an unconditional one

The PRD assumed a permit sector code could be matched to a curb segment. The research says it cannot: the signage file carries no sector field (15,866 panels say the constant `S3R`, 999 say the literal `SECTEUR XX`), the city's permit file has 238 sectors but no geometry, and no open polygon layer exists. Handicap placards are different: the entitlement has no geographic scope, so a declared placard genuinely satisfies the rule. EV and loading are different again: they depend on an activity ("while charging", "while loading") the app cannot observe.

**Decision:** the driver declares credentials in settings — a permit number, a handicap placard, an EV. A declared credential lifts only rules that name it:

- **Handicap** lifts handicap-reserved rules outright; the placard has no zone.
- **Permit** produces a *conditional* status: allowed only if the permit actually covers this curb. With no permit declared, the same curb reads as restricted, "Permit holders only". With one declared, the app says "allowed if your permit covers this sector" and never asserts that it does. The declaration is the presence of an optional permit number, which is never verified; see ADR 0023.
- **EV** does not lift anything by itself; EV rules stay conditional and carry an explicit "only while charging" warning.

Loading stays a displayed condition, never a granted credential. The permit number is stored in app-private storage, excluded from device backup, and never checked against the city's weekly issuance file in the first release.

**Consequences:** the status vocabulary needs a conditional state distinct from allowed and from restricted. The details view must always show the condition behind a conditional answer. If a sector-boundary dataset appears later, conditional can be upgraded to a real answer without changing the app's vocabulary.

**Rejected:** matching a sector code to a segment (no join exists); a blanket "I hold a permit" toggle that claims legality everywhere (over-permissive outside the holder's sector); treating EV ownership as satisfying a charging rule.
