# The dataset ships with the app and is refreshed only by app updates

The city republishes the sign inventory weekly, and the bundle is fixed at build time. Everything about freshness in the first release is therefore a release question, not a runtime one.

**Decision:** the first release **bundles the dataset** and has **no in-app refresh, no expiry and no build-time age gate**. Data changes reach the driver only through a new app release. The About screen shows the dataset date, and the standing disclaimer lists stale rules alongside snow, paid parking and uncovered boroughs. A driver on an old build sees an old date and an old answer; the app never degrades to Unknown because of age, and never fetches anything.

**Consequences:** correctness depends on the release cadence, and that is accepted for the MVP. The bundle format is still versioned (`datasetVersion`, `builtAt`, parser version) so a later static-refresh mechanism can be added without a migration, and so a report can name the exact dataset it was filed against. The pipeline must be reproducible from the committed extract — the same inputs produce the same bundle — otherwise a post-launch fix cannot be traced to a cause. This limitation is stated in the specification (`docs/SPEC.md`), not hidden.

**Rejected (for now, not forever):** an in-app refresh from a static artifact (a second data path and a larger test matrix before the product is validated); a build gate that blocks releases on data older than 30 days (extra process before there is a cadence to enforce); expiring the data to Unknown after N months (turns a working app into a useless one); hiding the dataset date (leaves the driver unable to judge the answer).

**Follow-up after MVP:** dataset management — scheduled pipeline runs, freshness gating, and static delivery — is the next work item, and the versioned bundle is the seam it plugs into.
