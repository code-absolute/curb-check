# The basemap needs a connection; rules and reminders do not

The dataset is bundled in the app, so status, the parked-car card and local notifications work with no network. The basemap is different: the prototype renders MapLibre Compose against OpenFreeMap Liberty, which is a remote, keyless tile service. The PRD's offline requirement talked about caching the dataset, which the bundle already does, and never mentioned tiles.

**Decision:** in the first release the **basemap is online**. Rules and reminders are offline. No basemap is bundled. When there is no connection the app keeps whatever the map SDK has cached; if that is nothing, it shows a plain "map unavailable offline" state while the segment card and parked-car card still show street, side, status and move-by. The requirement is reworded accordingly: offline applies to rules and reminders, not to map tiles.

**Consequences:** the app stays near the size of the dataset rather than carrying tens of megabytes of tiles, and uses the map stack the prototype already has. The parked-car card must never depend on the map rendering: it is the offline surface. Tile failures must fail fast and quietly, not block the status. OpenFreeMap is free and keyless but has no SLA, so its style URL is one configurable constant with a fallback provider, and attribution is shown.

**Rejected:** bundling a Montreal basemap in the first release (a second pipeline and a much larger app); dropping offline entirely (a parked car in a garage loses the screen that matters); a paid provider with offline regions (key, cost and vendor lock-in before the product is validated).
