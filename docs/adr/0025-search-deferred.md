# Search is deferred, and will be an online geocoder

The first release browses the map: pan, zoom, "locate me", favourites, and the parked-car card. There is no search field. Address search was only ever part of plan-ahead, and plan-ahead is deferred with it.

**Decision:** no search in the first release. When search arrives it is an **online geocoder**: the driver types an address, the service returns coordinates, and the app resolves those coordinates to a curb segment and jumps the map there. No bundled street index is built in the meantime, and no civic-number search is attempted from the dataset.

**Consequences:** the map is the only way to reach an arbitrary place in v1, so favourites and "locate me" carry the repeat-parking case. The future geocoder is a resolution step, not a rule source: it produces a point, and the status still comes from the bundled rules. Because it is online, it needs a no-connection state and must not block the map when it fails. The provider is chosen later; nothing in the current design depends on which one.

**Rejected:** a bundled street/intersection index over the 5,242 geobase names (cheap and offline, but it is a second search model to build and maintain before the product is validated); no search ever (leaves the app unusable away from home); geocoding at launch with an API key (a runtime dependency and a vendor decision made before it is needed).
