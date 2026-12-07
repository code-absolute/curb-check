# Bundle a derived dataset; no runtime backend for the first release

The 102 MB of raw Montreal open data in the prototype (72 MB road geometry, 30 MB sign inventory) made on-device data look infeasible and motivated a Ktor + MongoDB service. Measured in its shipping form the same data is 3–4 MB: 842k coordinates delta-varint encode to 2.0 MB gzipped, and 143,962 sign rows collapse to a 1,530-entry rule dictionary plus integer references.

**Decision:** a build-time pipeline derives a compact, read-only dataset and bundles it in the app. The first release runs with no runtime backend. The pipeline is a local, versioned tool; its output carries the source publication date. Publishing the same artifact to object storage for updates is a later delivery change, not an architecture change.

**Consequences:** no network in the critical path, works offline, nothing to operate. Data refreshes only with an app release until pack hosting exists. All rule interpretation moves into the pipeline, where it is testable and versioned, rather than into the app at runtime.

**Rejected:** serving bounding-box queries from a backend (prototype), which buys nothing at 3–4 MB and adds uptime, cost and privacy obligations; shipping the raw exports, which is what made bundling look impossible.
