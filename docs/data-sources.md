# Data sources

Checked against the open-data portal on 2026-12-04. The first table is what the pipeline reads; the second is recorded so the search is not repeated.

## Used by the pipeline

| Dataset | What it gives | Geometry | Cadence | Licence |
|---|---|---|---|---|
| [Signalisation (stationnement sur rue)](https://donnees.montreal.ca/dataset/stationnement-sur-rue-signalisation-courant) | Every parking sign panel: rule text, arrow, pole id, coordinates, state | Pole points | Daily | CC-BY 4.0 |
| [Vignettes de stationnement](https://donnees.montreal.ca/dataset/vignettes-stationnement) | Permit issuance history: 238 sectors, borough-local numbers | **None** | Weekly | CC-BY 4.0 |

Current extract: 145,334 rows, 118,971 `Réel`, 89,445 poles. The extract is not committed: run `scripts/fetch-signalisation.sh` (or `./gradlew :server:fetchSignalisation`) to download the current file. The dataset updates daily, so those counts are a snapshot. The permit file has no geometry and the signage file has no sector number, so the two cannot be joined; see ADR 0004.

## Adjacent layers, not in the first dataset

| Dataset | What it gives | Why it is not a substitute |
|---|---|---|
| [Aires de livraison sur rue](https://donnees.montreal.ca/dataset/aires-livraison-sur-rue) | Loading-zone polygons | Enriches loading conditions; does not carry general parking rules |
| [Stationnements municipaux tarifés](https://donnees.montreal.ca/dataset/stationnements-municipaux-tarifes-sur-rue-et-hors-rue) | Paid on-street and off-street places, regulations and periods (Agence de mobilité durable) | Authoritative for paid parking, which the sign inventory only labels on a few hundred panels |
| [Secteurs de déneigement](https://donnees.montreal.ca/dataset/secteur-deneigement) | Snow-removal sector polygons, per season | Says where a sector is, not when a ban is in force |
| [Stationnements gratuits et payants (déneigement)](https://donnees.montreal.ca/dataset/stationnements-deneigement) | Off-street lots free during snow operations | Relief parking, not curb rules |
| [Secteurs de référence — PUM 2050](https://donnees.montreal.ca/dataset/secteurs-reference-dispositions-stationnement-plan-urbanisme-mobilite-2050) | Planning reference areas around transit | Planning policy, not posted rules |
| [Poteaux de signalisation](https://donnees.montreal.ca/dataset/poteaux-signalisation) | Pole inventory | No rules attached |

## Borough coverage

`Réel` panels and the most recent recorded action, from the 2026-12-04 extract:

| Borough | Panels | Last action |
|---|---:|---|
| Ahuntsic-Cartierville | 14,118 | 2026-12-02 |
| Ville-Marie | 13,611 | 2026-12-02 |
| Mercier–Hochelaga-Maisonneuve | 13,224 | 2026-12-03 |
| Le Plateau-Mont-Royal | 12,823 | 2026-12-03 |
| Rosemont–La Petite-Patrie | 11,712 | 2026-12-03 |
| Côte-des-Neiges–NDG | 10,872 | 2026-12-02 |
| Le Sud-Ouest | 10,496 | 2026-12-02 |
| RDP–Pointe-aux-Trembles | 10,334 | 2026-12-03 |
| Villeray–Saint-Michel–Parc-Extension | 9,600 | 2026-12-01 |
| Anjou | 3,955 | 2026-12-01 |
| Outremont | 3,753 | 2026-09-02 |
| Saint-Laurent | 1,367 | **2017-07-04** |
| Saint-Léonard | 1,088 | **2020-12-23** |
| Montréal-Nord | 940 | 2026-10-14 |
| Lachine | 840 | 2026-11-12 |
| Île-Bizard–Sainte-Geneviève | 90 | **2021-08-07** |
| (blank borough) | 88 | 2026-07-06 |
| Verdun | 26 | 2025-11-03 |
| LaSalle | 17 | 2026-10-13 |
| Pierrefonds-Roxboro | 17 | 2025-08-21 |

## Permit sectors

The permit file is the only sector source on the portal, and it is not a map.

- 891,014 issuance rows, **238 sectors**, each with a borough-local number that is unique city-wide, a free-text name, the borough, the permit number, the payment date and the amount.
- **The permit number begins with the sector number in all 891,014 rows** (sector `32` → permit `32164GZC`). A permit therefore encodes its own sector.
- Sector names are prose, not identifiers: 49 of 238 exactly match a geobase street name (`Avenue Laurier`, `Beaumont`, `Christophe-Colomb`); many describe a span (`11e Av, côté Est entre Saint-Louis et Saint-Joseph`, `472 à 498 boulevard Saint-Joseph`); others name a park, an institution or an area (`Université de Montréal (partie Ouest)`, `BASE MILITAIRE`, `Secteur Radisson`).
- There is no polygon layer for SRRR sectors, and the signage file carries no sector number (`S3R` is constant, `SECTEUR XX` is a literal placeholder). `Secteurs de référence — PUM 2050` is a decoy: it marks 750 m metro/REM and 500 m SRB catchments for planning provisions, not permit zones.

The 2026-12-04 file covers 16 boroughs; Lachine appears (22 sectors) despite the dataset notes saying it is not on SRRR, while Île-Bizard–Sainte-Geneviève and Montréal-Nord are absent. Sector counts range from 35 (Rosemont–La Petite-Patrie) to 1 (RDP–Pointe-aux-Trembles).

## What does not exist

- **No borough-specific parking-rule dataset for LaSalle or Saint-Laurent.** The CKAN search, the Données Québec mirror and the city pages return only the city-wide SIGNALEC extract. There is no alternative source to fall back on.
- **No permit-sector polygons.** The permit file lists sectors but not where they are; the city's interactive map is a visualisation, not an open layer.
- **No `FLECHE_PAN` enumeration.** No primary source maps the arrow codes to left/right or start/end.
- **No dataset of temporary snow signage**, and no dataset of winter bans that are announced by phone.

## Saint-Laurent and LaSalle

**Saint-Laurent** has 1,367 `Réel` panels, none touched since 2017-07-04. Since 2023 the borough has been re-signing its streets — five-metre intersection clearance, new alternating time slots, and resident-only (SRRR) zones around REM stations — with work continuing to 2027. The published rows predate that revision, so the data is not merely stale: it describes a street configuration the borough has been replacing. Treating the borough as not covered is the only defensible option.

**LaSalle** has 17 `Réel` panels. Its winter restrictions are printed on permanent Info-Stationnement panels with a phone number to call to learn whether a ban is in force, plus temporary signs during operations. Neither mechanism is in SIGNALEC, so even a complete LaSalle extract would not make its winter rules computable offline. Verdun and Pierrefonds-Roxboro use similar permanent winter signage; Pierrefonds adds a fixed 01:00–07:00 window from 1 November to 1 April.
