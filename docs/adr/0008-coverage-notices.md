# Gaps in the data are shown as coverage notices, never as status

Some things the app cannot know are not about one curb segment's rules but about the limits of the dataset: temporary snow-removal signage is installed ad hoc and never appears in the inventory; several boroughs have not recorded a sign action in years; some panel texts will fail to parse. Folding these into the status would either hide them or destroy the answer everywhere.

**Decision:** these limitations are **coverage notices** — shown with the status, never replacing it. Three kinds:

- **Snow season** — during the city's snow-removal period the app states that temporary snow signs are not in its data, that the app cannot know when they are posted, and that posted rules still apply. Shown as a seasonal banner and on every parked-car card. No city-wide date exists (boroughs start between 1 November and 1 December); the notice uses a conservative 1 November – 15 April window and says it is approximate. Some boroughs go further and announce winter bans by a phone number printed on permanent panels, or keep the ban on permanent panels rather than temporary ones; that mechanism cannot be modelled either and falls under the same notice.
- **Borough not covered** — a borough whose inventory is stale or token is treated as not covered: every segment there is Unknown, with a borough-level notice naming the borough and saying posted signs still apply. The pipeline computes the flag from latest action date and panel density. Status is never computed from data the city does not maintain.
- **Unparsed or unmatched panel** — a segment whose sign text could not be parsed says so, and its status is Unknown per ADR 0005.

**Consequences:** the disclaimer wording is stable and legal-friendly ("posted signs always take precedence"), while data-quality caveats are specific and local. Notices are part of the dataset, so the pipeline can add or retire them without an app change.
