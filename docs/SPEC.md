# CurbCheck — Specification

Normative behaviour of the first release. `MUST`, `MUST NOT`, `SHOULD` and `MAY` are used in their usual sense; a requirement is identified so a test, a bug or a review can cite it. Decisions and their rationale live in `docs/adr/`; data inventory in `docs/data-sources.md`. Where this document and an ADR disagree, the ADR wins and this document is corrected.

Version 1.0 · 2026-12-04 · Android first, Kotlin Multiplatform, Montreal only.

## 1. Purpose and scope

CurbCheck answers, for one side of one street at one moment: **can I park here, why, and when must I move?**

The first release is a map with a six-state overlay, a segment detail that shows the computed answer next to the posted panels, a parked car with a move-by time and local reminders, favourites, a report action and settings. It ships in French and English, works without location permission, and needs no network for its answers or reminders.

Out of scope: paid parking and meters, plan-ahead, address search, accounts, sync, payments, occupancy, multi-city, iOS parity.

## 2. Terms

| Term | Definition |
|---|---|
| **Curb segment** | One side of one street between two consecutive sign poles or an intersection. The only reporting unit. |
| **Panel** | One physical sign and the rule it carries. One panel is one rule; sign assemblies are not inferred. |
| **Rule** | `(time windows, prohibition, exceptions[])` parsed from a panel. |
| **Window** | A recurring weekly period intersected with an annual month/day range. |
| **Credential** | A declaration by the driver: permit number present, handicap placard, EV. |
| **Permissive status** | Allowed, Conditional, Time-limited. |
| **Restrictive status** | No stopping, No parking. |
| **Move-by** | The earliest future instant at which the parked car's current permission ends. |
| **Now** | The device instant evaluated in `America/Toronto`, not the device timezone. |

## 3. Data model and bundle

### 3.1 Inputs

- **Signage:** SIGNALEC `Signalisation (stationnement sur rue)`, daily, CC-BY 4.0. 2026-12-04 extract: 145,334 rows, 118,971 `Réel`, 89,445 poles, 1,416 distinct panel texts.
- **Geometry:** Géobase street sides, 91,497 sides, 45,814 street segments, 5,242 street names.
- **Permits:** `Vignettes de stationnement`, weekly, 238 sectors, no geometry. Not joinable to a curb and not bundled.

### 3.2 Bundle contract

**DATA-1** The release **MUST** ship a precomputed bundle inside the app. The app **MUST NOT** fetch rules, segments or dataset updates at runtime.

**DATA-2** The bundle **MUST** carry a manifest with `schemaVersion`, `datasetVersion`, `builtAt`, `parserVersion`, `coveredBoroughs[]` and record counts.

**DATA-3** The build **MUST** be deterministic: the same extract, parser version and configuration produce a byte-identical bundle.

**DATA-4** The bundle **MUST** contain, per segment: geometry, `streetName`, `streetType`, compass `side`, bounding cross streets (or the fallback described in 3.4), `borough`, coverage flag, panels, and parsed rules. `segmentId` is pipeline-scoped and **MUST NOT** be persisted by the app as identity.

**DATA-5** A segment record **MUST** keep the source panel text and pole id for every rule, so the detail can show the signs verbatim.

### 3.3 Coverage

**DATA-6** Covered boroughs are 13 of 19: Ahuntsic-Cartierville, Ville-Marie, Mercier–Hochelaga-Maisonneuve, Le Plateau-Mont-Royal, Rosemont–La Petite-Patrie, Côte-des-Neiges–Notre-Dame-de-Grâce, Le Sud-Ouest, RDP–Pointe-aux-Trembles, Villeray–Saint-Michel–Parc-Extension, Anjou, Outremont, Montréal-Nord, Lachine.

**DATA-7** These **MUST** be treated as not covered: Saint-Laurent, Saint-Léonard, Île-Bizard–Sainte-Geneviève, Verdun, LaSalle, Pierrefonds-Roxboro, and rows with no borough. Their segments **MUST** be Unknown with the coverage notice.

**DATA-8** Permit sectors **MUST NOT** be inferred or attached to segments. No join exists between a panel and a sector.

### 3.4 Naming

**UI-NAME-1** A segment label **MUST** be `<street> <type>, <compass side>, entre <A> et <B>`; with one intersection it **MUST** be `près de <A>`; with none, street and side only.

**UI-NAME-2** Labels **MUST** be localized (`côté nord` / `north side`). Cross-street names are source text and are not translated.

**UI-NAME-3** A favourite nickname is stored with the favourite and **MUST NOT** be written to the segment.

## 4. Rule evaluation

**RULE-1** Every panel **MUST** parse to one of: `noStopping`, `noParking`, `timeLimit(maxStayMinutes)`, each with zero or more windows and zero or more exceptions (`permit`, `handicap`, `evCharging`, `loading`).

**RULE-2** A window **MUST** combine a weekly day/time set with an annual month/day range that has no year and recurs every year. Ranges that cross 31 December **MUST** be handled. Evaluation **MUST** use `America/Toronto`.

**RULE-3** A panel that cannot be parsed **MUST** make its segment Unknown, and the panel **MUST** be shown in the detail with a note that it was not applied.

**RULE-4** A bare panonceau that cannot be attached to a sign **MUST NOT** be applied. It **MUST** be listed as present and not applied.

**RULE-5** Panel-to-side attachment **MUST** follow the calibrated arrow mapping. Codes that calibration does not resolve **MUST** make their segment Unknown. No convention may be assumed.

**RULE-6** Severity applies only among simultaneously active prohibitions: `noStopping > noParking > timeLimit`.

**RULE-7** Credentials **MUST** filter rules and **MUST NOT** rank against prohibitions.

## 5. Status derivation

**STAT-1** A segment **MUST** resolve to exactly one of six statuses: `NoStopping`, `NoParking`, `Conditional`, `TimeLimited`, `Allowed`, `Unknown`.

**STAT-2** Status **MUST** be computed in this order, stopping at the first that applies:

1. Borough not covered, or the segment has no usable rule data → **Unknown**.
2. Any panel on the segment failed to parse, or its side is unresolved → **Unknown**.
3. An active `noStopping` rule not satisfied by a credential → **No stopping**.
4. An active `noParking` rule not satisfied by a credential → **No parking**.
5. An active rule whose declared credential leaves it conditional (`permit`, `evCharging`) → **Conditional**.
6. An active `timeLimit` rule → **Time-limited**.
7. Otherwise → **Allowed**.

**STAT-3** With no active rule and at least one parsed rule → **Allowed**. With no parsed rule at all → **Unknown**. There is no "no posted restriction" state.

**STAT-4** A permit panel with no permit declared **MUST** read No parking with the reason "permit holders only". With a permit declared it **MUST** read Conditional and **MUST NOT** assert that the permit covers the sector.

**STAT-5** An EV panel **MUST** read No parking without an EV declaration, and Conditional with the explicit condition "only while charging" with one.

**STAT-6** A handicap declaration **MUST** lift handicap exceptions outright. Loading **MUST** remain a displayed condition and **MUST NOT** be grantable.

**STAT-7** The detail **MUST** show the next instant at which the status changes, and what it becomes.

**STAT-8** The status **MUST** be recomputed when the app returns to the foreground and when the evaluated minute changes while the screen is visible.

## 6. Move-by

**MOVE-1** Move-by **MUST** be the earliest future instant at which the parked car's current permission ends, evaluated at candidate boundaries: every rule window start and end, every annual date-range boundary, and `arrival + maxStay` for each active time-limit rule.

**MOVE-2** A rule window ending **MUST NOT** produce a move-by unless a restrictive status begins at that instant.

**MOVE-3** A posted maximum stay **MUST** be measured from arrival and **MUST** apply only while its rule is active. Arriving after the window opens shortens the remaining stay; a stay that would end after the window closes ends at the window close only if a prohibition then applies.

**MOVE-4** If the car is already restrictive, there **MUST** be no move-by; the card **MUST** show the next permissive instant ("allowed from …").

**MOVE-5** If the segment is Unknown, there **MUST** be no move-by and no reminder; the card **MUST** say the data is insufficient.

## 7. Parked car

**CAR-1** A parked car **MUST** store the segment (as a point plus resolved reference), the arrival time, the chosen lead time and the scheduled reminder ids.

**CAR-2** Setting a car **SHOULD** default to the nearest segment. When two candidate sides are within 10 m, the app **MUST** ask which side and **MUST** offer a one-tap switch to the other side or another segment.

**CAR-3** The arrival time **MUST** be editable, and editing it **MUST** recompute move-by and reschedule reminders.

**CAR-4** The car **MUST** be clearable from the card and from both notifications.

**CAR-5** A car on an Unknown segment **MAY** be set, and **MUST NOT** schedule a reminder.

## 8. Notifications

**NOTIF-1** At most two local notifications per parked car: a **lead** reminder at `move-by − lead` and a **move-now** alert at `move-by`.

**NOTIF-2** The lead reminder **MUST** be scheduled only when `move-by − lead` is in the future. The move-now alert **MUST** always be scheduled.

**NOTIF-3** Both notifications **MUST** carry an "I moved my car" action that clears the car and cancels the other notification.

**NOTIF-4** Reminders **MUST** fire with the app closed, **MUST** be rescheduled after reboot and after a timezone change, and **MUST NOT** fire for a car that was cleared.

**NOTIF-5** Notification permission **MUST** be requested when the first reminder is scheduled. On denial the app **MUST** keep the parked-car card as the reminder surface and **MUST NOT** re-prompt after a permanent denial; it **MUST** offer a link to system settings instead.

**NOTIF-6** Lead time **MUST** be one of 15, 30, 60 or 120 minutes; the default **MUST** be 30.

## 9. Favourites

**FAV-1** A favourite **MUST** store the tapped coordinate, the label at save time and an optional nickname.

**FAV-2** Opening the list **MUST** resolve each point to the segment containing it in the current bundle. Live status **MUST** be evaluated against the current rules.

**FAV-3** A point that resolves to no segment **MUST** be shown as "no longer on a known curb", **MUST NOT** be silently deleted, and **MUST** be removable.

**FAV-4** Favourites **MUST** be local only, **MUST NOT** be synced, and **MUST NOT** appear in telemetry.

## 10. Reporting contract

**REP-1** A report **MUST** be one document in an append-only collection with exactly these fields: `segmentId`, `lat`, `lng`, `clientTime`, `status`, `ruleSummary`, `appVersion`, `datasetVersion`, `locale`, `platform`, optional `note` (≤ 500 characters), and a server-assigned `createdAt`.

**REP-2** Security rules **MUST** allow create only; read, update and delete **MUST** be denied to all clients. App Check **MUST** be enforced.

**REP-3** The app **MUST NOT** read reports back and **MUST NOT** offer report history.

**REP-4** A report that cannot be written **MUST** be queued on the device (maximum 20), retried on launch and connectivity, and shown as "saved on this device, not sent yet". The app **MUST** claim "sent" only after the write resolves, and a full queue **MUST** stop accepting reports rather than growing.

**REP-5** There **MUST NOT** be an email or clipboard fallback.

**REP-6** No report field **MAY** contain coordinates beyond the segment's own point, a permit number, a parked-car history or an attachment.

## 11. Settings and credentials

**SET-1** The permit field is optional free text, trimmed, ≤ 32 characters. Any non-empty value **MUST** be treated as a declared permit; an empty value **MUST** be treated as none. The value **MUST NOT** be validated, verified, displayed outside settings, logged or transmitted.

**SET-2** Handicap and EV **MUST** be boolean declarations. Loading **MUST NOT** be a setting.

**SET-3** Settings **MUST** be stored in app-private storage. The permit number **MUST** be excluded from device backup and transfer.

**SET-4** The permit number **MUST NOT** appear in a crash report, a telemetry event or a report.

## 12. Permissions and offline behaviour

**PERM-1** No permission **MUST** be requested on first launch.

**PERM-2** Location **MUST** be requested only from an explicit "locate me" action or when setting a parked car without an existing grant. A denial **MUST NOT** change any status, and the parked car **MUST** fall back to the selected segment or map centre.

**PERM-3** Notification permission **MUST** be requested only when a reminder is scheduled (see NOTIF-5).

**PERM-4** The app **MUST** function without location permission: pan, zoom, tap, favourites and the parked-car card.

**PERM-5** Status and reminders **MUST** work with no network. The basemap **MUST NOT** be bundled; when tiles are unavailable the app **MUST** show a map-unavailable state without blocking the segment card, the parked-car card or the reminder.

## 13. UI and copy

**UI-1** Every user-facing string **MUST** exist in French and English; French is the default and English follows the system language. A missing translation **MUST** fail the build.

**UI-2** The detail **MUST** show the computed answer, the plain-language reason, the next change, and a details section with source panels verbatim in French. Panels present but not applied **MUST** be listed with a note.

**UI-3** A conditional answer **MUST** name its condition.

**UI-4** The About screen **MUST** show the dataset date and `datasetVersion`.

**UI-5** A snow notice **MUST** be shown from 1 November to 15 April stating that posted rules still apply, temporary snow signage is not covered, and some boroughs announce bans by phone.

**UI-6** An uncovered borough **MUST** produce a notice naming the borough and the reason, alongside Unknown statuses.

**UI-7** A standing disclaimer **MUST** state that CurbCheck is guidance, not a legal guarantee, that posted signage prevails, and that paid parking, meters, rates, temporary snow signage and holidays are not modelled.

**UI-8** Sign text **MUST** remain in French; the computed answer and reasons **MUST** be localized.

## 14. Telemetry

**TEL-1** Analytics **MUST** use a fixed, versioned schema of counts and coarse outcomes: `parked_car_set`, `reminder_scheduled`, `reminder_fired`, `reminder_cleared`, `reminder_failed`, `report_submitted`, `coverage_notice_shown`, each with enumerated, non-identifying parameters.

**TEL-2** Telemetry **MUST NOT** contain coordinates, permit number, note text, favourite or segment identity, or contacts.

**TEL-3** Crashlytics **MUST** carry stack traces and app state only.

**TEL-4** Disabling analytics **MUST NOT** affect status, reminders or reports.

## 15. Acceptance criteria

| Requirement | Passing test |
|---|---|
| DATA-1, DATA-3 | Build twice from the same extract; bundles are byte-identical; the app makes no rules request at runtime. |
| DATA-6, DATA-7 | Every segment in an excluded borough resolves Unknown with the notice; every segment in a covered borough resolves to one of the six. |
| RULE-2 | Panels with annual ranges evaluate correctly on both sides of 1 January and inside/outside the range. |
| RULE-3, RULE-4 | A segment with an unparsable panel is Unknown; a bare panonceau is listed, not applied, and does not lift anything. |
| STAT-2 | A segment with simultaneous no-stopping and time-limit rules reads No stopping; with only a time limit, Time-limited. |
| STAT-3 | A covered segment with parsed rules but none active reads Allowed; one with no rule reads Unknown. |
| STAT-4 | A permit panel reads No parking without a permit number and Conditional with one; the text never asserts coverage. |
| STAT-5 | An EV panel reads No parking without the declaration and Conditional with "only while charging" with it. |
| MOVE-1, MOVE-3 | Arrival at 09:00 in a 2 h window 08:00–22:00 gives move-by 11:00; arrival at 21:00 gives no move-by and Allowed after 22:00. |
| MOVE-4 | A car set inside an active prohibition shows "allowed from" and no move-by. |
| NOTIF-2, NOTIF-3 | A move-by less than one lead away schedules only the move-now alert; clearing from either notification cancels the other. |
| NOTIF-4 | A reminder fires with the app force-stopped; a reboot preserves it; a cleared car never fires. |
| CAR-2 | Two candidate sides within 10 m produce a side prompt; one tap switches the car. |
| FAV-2, FAV-3 | A favourite still resolves after a bundle rebuild; a point off the network shows the unavailable state. |
| REP-1, REP-2 | An anonymous client can create a valid document and cannot read, update or delete any. |
| REP-4 | A report filed offline appears as unsent, sends on reconnect, and never shows as sent before the write resolves. |
| SET-1, SET-3 | An empty permit field yields "permit holders only"; a filled one yields Conditional; the value is absent from backup, logs and events. |
| PERM-1, PERM-4 | Fresh install opens the map with no system prompt, and every segment remains reachable by pan and tap. |
| UI-1 | A string with only one language fails the build. |
| UI-2 | A segment with three panels shows all three verbatim; an unapplied panonceau is marked. |
| UI-5, UI-7 | The snow notice appears on 1 November and not on 16 April; the disclaimer names every excluded domain. |
| TEL-2 | Captured event payloads contain no coordinate, permit value or note text. |

## 16. Release gates

1. **Arrow calibration.** Map `2`/`3` to a side against a recorded field or Street View sample; confirm consistency. Otherwise every arrow-governed segment ships Unknown. 8,345 poles carry both codes; 8,227 carry a different rule on each.
2. **Bilingual parity.** Both languages present for every string, notification action and store asset.
3. **Report security.** Create-only rules, App Check enforced, schema validated, note capped, retention recorded, triage destination named.
4. **Bundle determinism.** Reproducible build and recorded manifest.
5. **Disclaimer review.** Both languages, with the excluded domains named.

## 17. Open issues

- Report retention period, and who triages reports before beta.
- Online geocoder provider, when search is added.
- iOS follow-up timing, after Android validates the reminder flow.

## 18. Decision index

ADR 0001 bundled dataset · 0002 curb segment · 0003 rules as windows · 0004 declared credentials · 0005 six statuses · 0006 annual date ranges · 0007 parked car · 0008 coverage notices · 0009 move-by · 0010 two notifications · 0011 plan-ahead deferred · 0012 paid parking deferred · 0013 arrow calibration · 0014 one panel is one rule · 0015 online basemap · 0016 telemetry schema · 0017 bilingual · 0018 naming · 0019 report channel · 0020 dataset ships with release · 0021 permissions in context · 0022 favourite is a point · 0023 permit number declares presence · 0024 no holiday model · 0025 search deferred.
