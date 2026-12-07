# Panel parser corpus and strategy

Ticket: 06 - Panel parser corpus and strategy (#7).
Dataset: SIGNALEC `signalisation_stationnement.csv`, downloaded 2026-12-07 from the
Montreal open-data portal. Manifest in `panel-corpus.manifest.json`.

## Summary

- **1,416 distinct `Réel` panel texts**, 119,017 panels.
- A hand-written token grammar parses **1,415 of 1,416 texts** (119,014 of 119,017 panels).
- **1,211 texts auto-classified**, 202 need a human decision, 2 are panonceaux that must never be applied, 1 unparsable.
- 160 structural families. The top 25 cover 95.9% of panels; 24 texts cover 50%, 139 cover 80%, 472 cover 95%.
- 122 texts occur exactly once (long tail of one-off wordings).
- **Recommendation: hybrid.** Normalization layer + hand-written recursive-descent grammar + table-driven closed vocabularies, with an explicit Unknown tail. Not a text table.

## Method

Every distinct text is tokenized after normalization (uppercase, accent folding for
matching, glued-token repair such as `1AVRIL` -> `1 AVRIL`, `14h30h` -> `14h30`,
`EXCEPTEAUTOBUS` -> `EXCEPTE AUTOBUS`). A parser then consumes components in any order:
prohibition prefix, max-stay duration, time windows, day sets, annual date ranges,
exception clauses and display-only conditions. Whatever it cannot consume is kept as
residual text; a text with residual text is `unparsable`. A text that parses but raises a
semantic question (ambiguous ordering, unmodelled calendar, vehicle scope, ...) is
`review`. Everything else is `auto`.

The corpus is `panel-corpus.jsonl`: one record per text with the verbatim text, its RPA
codes, panel count, family, classification, reasons and the expected rule (`prohibition`, `maxStayMinutes`, `windows[]`, `dateRanges[]`, `exceptions[]`, `conditions[]`, `flags[]`).

## What the grammar actually contains

The vocabulary is closed and small: **362 distinct raw tokens** across all texts
(including every number and time). The components observed:

| Component | Forms found |
|---|---|
| Prohibition | `\A` / `A` no stopping (145 texts), `\P` / `\\P` / `/P` no parking (944), bare `P` permissive/time limit (243), none (84) |
| Time windows | `9h-23h`, `8h30-11h30`, `9H @ 12H` (`@` = à), `8h à 12h`, `7h-09`, `9-23h`, adjacent `15H 17H`, multiple windows joined by `ET` / `OU`, overnight `19h-7h` and `24h-6h` |
| Day sets | single day, lists (`MARDI JEUDI`), ranges (`LUN A VEN`, `LUN. AU VEN.`, `LUNDI AU VENDREDI`), 7-day set (`LUN A DIM`) |
| Annual ranges | `1 AVRIL AU 1 DEC` (dominant), `1ER AVRIL - 30 NOV`, `15 MARS AU 15 NOVEMBRE`, year-crossing (`1 NOV AU 1 AVRIL`), month-only (`SEPT A JUIN`) |
| Exceptions | 27 payload kinds; permit 102, loading 66, handicap 29, school bus 17, window-only 12, taxi 8, ... |
| Conditions | school days, holidays, paid parking, reserved parking, loading dock, flashing/fixed, maintenance, both sides, temporary panel, vehicle scope |

Spelling is not stable: 26 texts use a misspelled or variant keyword (`EXEPTE`,
`ECXEPTE`, `VEMDREDI`, `LUNDRI`, `AVIL`, `D`ECOLE`, ...) and 13 need glued-token repair.

## Structural families

Family = `prohibition | max-stay bucket | window shape | date range | exception kinds | condition classes`.

| # | Texts | Panels | Family |
|---:|---:|---:|---|
| 1 | 422 | 43,773 | `noParking\|none\|time+days\|date\|exc:none\|plain` |
| 2 | 7 | 19,916 | `noStopping\|none\|allTimes\|nodate\|exc:none\|plain` |
| 3 | 5 | 13,412 | `noParking\|none\|allTimes\|nodate\|exc:none\|plain` |
| 4 | 35 | 8,726 | `noParking\|none\|time\|nodate\|exc:permit\|plain` |
| 5 | 44 | 3,725 | `noStopping\|none\|time+days\|nodate\|exc:none\|plain` |
| 6 | 24 | 3,586 | `noParking\|none\|allTimes\|nodate\|exc:handicap\|plain` |
| 7 | 144 | 3,078 | `noParking\|none\|time+days\|nodate\|exc:none\|plain` |
| 8 | 46 | 2,430 | `noParking\|none\|time+days\|nodate\|exc:permit\|plain` |
| 9 | 5 | 2,308 | `noParking\|none\|allTimes\|nodate\|exc:permit\|plain` |
| 10 | 63 | 2,051 | `noParking\|none\|time\|nodate\|exc:none\|plain` |
| 11 | 46 | 1,401 | `timeLimit\|31-60\|time+days\|nodate\|exc:none\|plain` |
| 12 | 2 | 1,220 | `noParking\|none\|allTimes\|nodate\|exc:ev\|plain` |
| 13 | 55 | 1,164 | `noParking\|none\|time+days\|nodate\|exc:loading\|plain` |
| 14 | 9 | 1,096 | `timeLimit\|61-120\|time\|nodate\|exc:none\|plain` |
| 15 | 35 | 917 | `noStopping\|none\|multi\|nodate\|exc:none\|plain` |
| 16 | 1 | 892 | `none\|none\|allTimes\|nodate\|exc:permit\|special` |
| 17 | 34 | 829 | `timeLimit\|<=30\|multi\|nodate\|exc:none\|plain` |
| 18 | 29 | 674 | `timeLimit\|61-120\|time+days\|nodate\|exc:none\|plain` |
| 19 | 40 | 658 | `timeLimit\|<=30\|time+days\|nodate\|exc:none\|plain` |
| 20 | 14 | 530 | `none\|none\|time+days\|nodate\|exc:none\|plain` |
| 21 | 4 | 420 | `timeLimit\|<=30\|allTimes\|nodate\|exc:none\|plain` |
| 22 | 1 | 373 | `noParking\|none\|multi\|nodate\|exc:none\|maintenance` |
| 23 | 1 | 352 | `noParking\|none\|allTimes\|nodate\|exc:taxi\|plain` |
| 24 | 4 | 327 | `noParking\|none\|allTimes\|nodate\|exc:none\|scope` |
| 25 | 6 | 265 | `timeLimit\|<=30\|time\|nodate\|exc:none\|school` |
| ... | 340 | 4,894 | 135 smaller families |

## Strategy recommendation

**Hybrid, with the hand-written grammar doing the structural work.**

1. **Normalization layer (table-driven).** Uppercase and accent-fold for matching;
   repair glued and misspelled tokens; normalize `@` to a range separator and `h`/`H`.
   This is a small ordered list of substitutions, each regression-tested by the corpus.
2. **Hand-written recursive-descent grammar** over the token stream, order-independent:
   prefix, optional duration, then repeatedly time range / day set / date range /
   exception / condition. It generalizes to wordings that are not in the corpus, which
   matters because the dataset updates daily and new texts appear without notice.
3. **Table-driven closed vocabularies** for days, months, exception payloads and
   display-only conditions. These are open-ended in principle (new exception wording),
   so each table entry is data, not code, and an unknown payload degrades to residual.
4. **Explicit Unknown tail.** Residual text means the segment is Unknown (RULE-3), never
   Allowed. A bare panonceau with no prohibition is listed but not applied (RULE-4).
5. **The corpus is the oracle.** Every text carries either an expected rule or an expected
   review classification; the Kotlin parser test asserts one record per text.

Why not the alternatives:

- **Pure table-driven** (one entry per text) would need 1,416 entries today and would
  silently cover less every day the dataset changes; it cannot generalize at all.
- **Pure hand-written grammar without vocabulary tables** would bury hundreds of
  exception/condition wordings in code and would still need a table for the open-ended
  payloads.
- The measured shape supports the split: the grammar is regular (24 texts cover half
  the panels, 158 families cover everything) but the tail is real (122 singleton texts),
  so the structure belongs in a grammar and the variability in data.

## Rule-model implications

The corpus shows the rule model in ADR 0003 needs these fields, beyond `(windows, prohibition, exceptions)`:

- `maxStayMinutes` only for `timeLimit`; a bare `P` is a *permissive* prefix with a
  limit, not a prohibition (243 texts).
- Multiple windows per rule, each with its own day set; a trailing day set applies to
  every preceding window without one.
- Windows may cross midnight (`start > end`) and may carry a date range that crosses
  the year boundary.
- Date ranges may omit the day (month-only, e.g. `SEPT A JUIN`): from = first day of
  month, to = last day of month.
- Exceptions need a kind, an optional own window, and a list (a panel can name more
  than one exception).
- Conditions that are displayed but never granted: loading dock, daycare, school days,
  hotel/reserved, temporary panel, flashing/fixed, paid parking.
- A `vehicleScope` qualifier for `AUX CAMIONS`, `AUX REMORQUES`, `VÉHICULES DE PLUS DE 2,3M`.
- A `bothSides` flag for `DEUX COTES` / `DES DEUX COTES`.

## Texts that need human interpretation

202 `review` texts, 2 not-applied panonceaux and 1 unparsable text. Grouped by the first matching question; a text
may raise more than one (the corpus lists all reasons per record).

<details><summary><strong>unparsable</strong> — 1 text, 3 panels</summary>

| Panels | Text |
|---:|---|
| 3 | RÉGLEMENTATION EN VIGUEUR POUR LE TERRAIN DE STATIONNEMENT 23H-7H SAUF ESPACES RÉSERVÉS ET DÉTENTEURS DE VIGNETTE STATIONNEMENT LUN AU VEN 7H-18H VIGNETTE OBLIGATOIRE |

</details>

<details><summary><strong>not applied (RULE-4)</strong> — 2 texts, 939 panels</summary>

| Panels | Text |
|---:|---|
| 892 | PANONCEAU EXCEPTÉ DETENTEURS DE PERMIS SECTEUR XX |
| 47 | PANONCEAU   15 AOUT - 28 JUIN |

</details>

<details><summary><strong>exception carries a window</strong> — 41 texts, 316 panels</summary>

| Panels | Text |
|---:|---|
| 38 | \P EXCEPTE HANDICAPES 9h-21h |
| 28 | \P EXCEPTE 09h-17h MARDI |
| 27 | \P EXCEPTE 09h-17h LUN. ET JEU. |
| 25 | \P EXCEPTE 8h - 12h MERCREDI 1er AVRIL - 30 NOV |
| 18 | \P EXCEPTE 09h-17h MERCREDI |
| 18 | \P EXCEPTE HANDICAPES 7h-18h LUN A VEN |
| 17 | \P EXCEPTE HANDICAPES 8h-18h |
| 9 | \P EXCEPTE 09h-12h MERCREDI 15 MARS AU 15 NOVEMBRE |
| 9 | \P EXCEPTE 09h-17h JEUDI |
| 9 | \P EXCEPTE HANDICAPES 7h-20h |
| 8 | \P EXCEPTE 09h-17h LUNDI |
| 8 | \P EXCEPTÉ LUNDI 12H-16H 15 MARS AU 15 NOVEMBRE |
| 8 | \P EXEPTE HANDICAPES 8h-18h LUN A SAM |
| 7 | \P EXCEPTE HANDICAPES 8h-16h LUN A VEN |
| 6 | \P EXCEPTE HANDICAPES 7h-9h ET 15h-17h LUN A VEN |
| 6 | \P EXCEPTE HANDICAPES 9h30-17h LUN A VEN |
| 6 | \P EXCEPTE MOTOS 1 AVRIL AU 1 NOV |
| 5 | \P EXCEPTE HANDICAPES 8h-20h LUN A VEN |
| 5 | \P EXCEPTE HANDICAPES 9h-21h LUN A SAM |
| 5 | \P EXCEPTÉ MARDI 9H-16H 15 MARS AU 15 NOVEMBRE |
| 4 | P TARIFE EXCEPTÉ DU 15 NOV AU 15 AVRIL AUX VÉHICULES MUNIS D'UN PERMIS SECTEUR 527 |
| 4 | \P EXCEPTE HANDICAPES 12h-19h |
| 4 | \P EXCEPTE HANDICAPES 8h-15h30 LUN A VEN |
| 4 | \P EXCEPTE HANDICAPES 9h30-21h |
| 4 | \P EXCEPTE TITULAIRE DE PERMIS 07h-17h LUN A VEN |
| 4 | \P excepté handicapés 10h - 16h |
| 3 | \P EXCEPTE HANDICAPES 8h-17h |
| 2 | \P  EXCEPTE HANDICAPES 9h-17h MER SAM |
| 2 | \P EXCEPTE 07h-19h MARDI |
| 2 | \P EXCEPTE HANDICAPES  9h30-16h |
| 2 | \P EXCEPTE HANDICAPES 10h-16h LUN A SAM |
| 2 | \P EXCEPTE HANDICAPES 10h-20h 21 JUIN AU 1 SEPT |
| 2 | \P EXCEPTE HANDICAPES 15h30-21h30 LUN A VEN |
| 2 | \P EXCEPTE HANDICAPES 16h-24h LUN A VEN |
| 2 | \P EXCEPTE HANDICAPES 7h-19h |
| 2 | \P EXCEPTE HANDICAPES 7h-9h ET 14h-17h LUN A VEN |
| 2 | \P EXCEPTE HANDICAPES 9h30-20h LUN A VEN |
| 2 | \P EXCEPTE LIVRAISON 8h - 16h LUN À VEN |
| 2 | \P EXCEPTÉ DETENTEURS DE PERMIS SECTEUR XX 17h - 24h |
| 2 | \P excepté motos  1er avril - 30 nov |
| 1 | \P EXCEPTE 09h-17h MAR. ET VEN. |

</details>

<details><summary><strong>school / class days</strong> — 48 texts, 670 panels</summary>

| Panels | Text |
|---:|---|
| 95 | P 15 MIN. 7h-18h JOURS D'ECOLE |
| 56 | P 15 MIN. 07h30-17h30 JOURS D'ECOLE |
| 53 | P 15 MIN 07h-16h JOURS D'ECOLE |
| 43 | \P 7h30-16h JOURS D'ECOLE |
| 41 | \A 7h-16h JOURS D'ECOLE |
| 29 | P 15 MIN. 07h30-16h JOURS D`ECOLE |
| 29 | P 15 MIN. 07h30-17h JOURS D`ECOLE |
| 28 | \P 7h30-17h JOURS D'ECOLE |
| 27 | \P 8h-16h JOURS D'ECOLE |
| 26 | \A 7h30-16h JOURS D'ECOLE |
| 23 | \P 7h-17h JOURS D'ECOLE |
| 21 | \P 7h-16h JOURS D'ECOLE |
| 20 | SAUF AUTOBUS SCOLAIRES JOURS DE CLASSE |
| 20 | \A 7h-18h   JOURS D'ECOLE |
| 19 | \A 8h-17h JOURS D'ECOLE |
| 12 | \P 7h30-9h ET14h30-16h30 JOURS D'ECOLE |
| 10 | P 15 MIN. 7h-8h30 ET 15h-18h   JOURS D'ECOLE |
| 10 | P 15 min 07h-09h ET 15h-18h JOURS D'ECOLE |
| 10 | P 15 min 07h30-09h ET 14h30-18h JOURS D'ECOLE |
| 9 | P DEBARCADERE 07h-08h30 ET 15h-17h30 JOURS D`ECOLE |
| 9 | \A 8h-16h JOURS D'ECOLE |
| 8 | \A 7h30-17h JOURS D`ECOLE |
| 7 | \P 7h30-15h JOURS D'ECOLE |
| 5 | \P 7h30-18h JOURS D'ECOLE |
| 4 |  P 15min DEBARCADERE 06h30-09h30 ET 15h-18h LUN A VEN JOURS D'ECOLE |
| 4 | 7H00 À 9H00 13H00 À 16H00 JOURS DE CLASSE SAUF AUTOBUS |
| 4 | P 15 MIN 7H-9H 15H 17H JOURS D'ÉCOLE |
| 4 | \A 7h30-18h JOURS D'ECOLE |
| 4 | \A 8h-9h30 ET 15h-16h JOURS D`ECOLE |
| 4 | \P 7h30-15h30 JOURS D'ÉCOLE |
| 3 |  P 15 MIN. 06h30-09h30 ET 15h-18h  LUN A VEN JOURS D'ECOLE |
| 3 | 15 MIN - LUN au VEN - JOURS DE CLASSE |
| 3 | P 15 MIN 8h30 - 17h30 JOURS D'ÉCOLE |
| 3 | P 15 min 07h-09h ET 14h-18h JOURS D'ECOLE |
| 3 | \A 7h30-17h30 JOURS D'ECOLE |
| 2 | 10 MIN - JOURS DE CLASSE |
| 2 | 10 MIN 7H À 17H JOURS DE CLASSE |
| 2 | P DEBARCADERE 7h30 - 15h30 JOURS D'ECOLE |
| 2 | \A 7h30-8h30 ET 15h-17h30 JOURS D'ÉCOLE |
| 2 | \P 15h-16h JOURS D'ECOLE |
| 2 | \P 7h30 - 8h30 et 15h - 16h30 JOURS D'ECOLE |
| 2 | \P 8h-14h30 JOURS D'ECOLE |
| 2 | \P 8h30-17h, jours d'école |
| 1 | 15 MIN JOURS DE CLASSE |
| 1 | 7H00 À 9H00 - 14H00 À 16H00 - SAUF AUTOBUS JOURS DE CLASSE |
| 1 | 7H30 À 16H30 - JOURS DE CLASSE |
| 1 | 9H00 à 15H30 JOURS DE CLASSE |
| 1 | \A 8h30-9h30 ET 15h30-16h30 JOURS D'ÉCOLE |

</details>

<details><summary><strong>holiday calendar</strong> — 1 text, 1 panel</summary>

| Panels | Text |
|---:|---|
| 1 | SABBAT ET JOURS DE FÊTE |

</details>

<details><summary><strong>vehicle scope</strong> — 6 texts, 392 panels</summary>

| Panels | Text |
|---:|---|
| 179 | \P AUX CAMIONS |
| 78 | \P AUX REMORQUES |
| 49 | \A VÉHICULES DE PLUS DE 2,3M |
| 37 | \P AUX AUTOBUS |
| 33 | \P CARAVANE  HABITATION MOTORISEE  VEHICULE RECREATIF |
| 16 | \A AUX CAMIONS |

</details>

<details><summary><strong>reserved parking</strong> — 15 texts, 591 panels</summary>

| Panels | Text |
|---:|---|
| 230 | P 15 MIN. RESERVE HOTEL |
| 211 | \A RESERVE AUTOBUS |
| 103 | \P RESERVE VEHICULES DU SERVICE DE LA POLICE |
| 8 | P 15 min RESERVE AUTOBUS |
| 7 | P RÉSERVÉ COMMUNAUTO |
| 6 | P RÉSERVÉ SEULEMENT DÉTENTEURS DE PERMIS # |
| 6 | \P RÉSERVÉ PERSONNE HANDICAPÉE |
| 4 | P 15 MIN   6h-9h ET 15h-18h  LUN A VEN  RÉSERVÉ GARDERIE |
| 4 | \P RESERVE HANDICAPES  8h - 16h LUN A VEN |
| 3 | P RÉSERVÉ LUN AU VEN 18 @ 8H ET SAM-DIM DÉTENTEURS DE PERMIS #11 |
| 2 | P 60 min 08h-20h réservé clinique vétérinaire seulement |
| 2 | P RÉSERVÉ AUX VISITEURS DE L'ÉGLISE - DIMANCHE 10H @14H |
| 2 | P RÉSERVÉ EN TOUT TEMPS DÉTENTEURS DE PERMIS # |
| 2 | RÉSERVÉ GARDERIE 20 MINUTES 7H-19H LUN AU VEN |
| 1 | \P RESERVE CAMPER TENTE ROULOTTE |

</details>

<details><summary><strong>paid / permit parking</strong> — 8 texts, 304 panels</summary>

| Panels | Text |
|---:|---|
| 234 | STATIONNEMENT TARIFÉ |
| 31 | HORAIRE DE STATIONNEMENT TARIFE 09h-18h LUN A VEN (PARCOJOUR) |
| 13 | PARCOMETRE |
| 9 | P VIGNETTE OBLIGATOIRE 7H-18H LUN À VEN |
| 7 | 120 MIN 7H00-21H00 - LUN À VEN (VIGNETTE) |
| 7 | HORAIRE DE STATIONNEMENT TARIFE 7h-22h |
| 2 | STATIONNEMENT PAYANT... |
| 1 | P TARIFE EXCEPTÉ  AUX VÉHICULES MUNIS D'UN PERMIS SECTEUR 508 |

</details>

<details><summary><strong>special use</strong> — 16 texts, 425 panels</summary>

| Panels | Text |
|---:|---|
| 151 | P A ANGLE |
| 123 | \A POMPIER URGENCE |
| 40 | P DEBARCADERE |
| 31 | \P (FLÈCHE SEULEMENT) |
| 28 | P EN FILE |
| 12 | P DEBARCADERE 07h-18h LUN A VEN |
| 11 | \P D'ICI AU COIN |
| 6 | P DEBARCADERE 7h-18h30 |
| 5 | P 15 MIN DEBARCADERE 07h30-16h LUN À VEN SEPT. À JUIN |
| 4 | P DEBARCADERE 07h-09h30 ET 15h30-18h LUN A VEN |
| 4 | P VELO |
| 3 | RAPPEL... |
| 3 | \A POMPIER URGENCE (400x600) |
| 2 | DÉBARCADÈRE |
| 1 | DÉBARCADÈRE 15 MIN 7H @ 9H |
| 1 | \P DANS LE CENTRE DU STATIONNEMENT |

</details>

<details><summary><strong>no max stay</strong> — 2 texts, 4 panels</summary>

| Panels | Text |
|---:|---|
| 3 | P LIVRAISON SEULEMENT 07h-12h MAR A VEN |
| 1 | P 19h-08h |

</details>

<details><summary><strong>open-ended window</strong> — 1 text, 1 panel</summary>

| Panels | Text |
|---:|---|
| 1 | 120 MIN - MAR 17H À MER 17H - JEU 17H À VEN 17H - SAM 17H À LUN 17H |

</details>

<details><summary><strong>parser assumption</strong> — 4 texts, 25 panels</summary>

| Panels | Text |
|---:|---|
| 11 | \P 19h DIMANCHE A 19h MERCREDI |
| 9 | \P 19h MERCREDI A 19h DIMANCHE |
| 4 | P 5min 07H 09H ET 14H-18H LUN. AU VEN. |
| 1 | \P 8h JEUDI A 8h LUNDI |

</details>

<details><summary><strong>no prohibition marker (permissive or non-parking panel)</strong> — 60 texts, 758 panels</summary>

| Panels | Text |
|---:|---|
| 266 | 8H À 17H - LUN MER VEN |
| 236 | 8H À 17H MAR JEU |
| 54 | Règlement 1333 Stationnement |
| 25 | STAT MUNICIPAL - 48H |
| 18 | STATIONNEMENT RESERVE AUX USAGERS DE L'ARENA - REMORQUAGE A VOS FRAIS |
| 11 | LUN MER VEN 8H À 12H - MAR JEU 13H À 17H |
| 9 | 8H À 12H MAR JEU 13H À 17H LUN MER VEN |
| 9 | STATIONNEMENT RESERVE |
| 9 | STATIONNEMENT RÉSERVÉ VÉHICULE DE PROMENADE  24H-8H |
| 8 | EXCEPTÉ VÉHICULES COMMUNAUTO |
| 8 | Stationnement réservé véhicule de promenade, VEN, 8h-12h, 1er AVRIL AU 1ER DÉC REMORQUAGE À VOS FRAIS |
| 7 | 15H00 À 18H00 - LUN À VEN |
| 5 | 60 MIN - 8H À 18H - LUN MER VEN |
| 5 | 60 MIN - 9H À 16H |
| 4 | 8H À 16H30 - LUN MER VEN |
| 4 | 8H À 16H30 - MAR JEU |
| 4 | EXCEPTÉ VÉHICULES AUTORISÉS |
| 4 | Espace réservé - Sécurité publique |
| 4 | STATIONNEMENT RÉSERVÉ AUX USAGERS DE L'ARÉNA REMORQUAGE À VOS FRAIS |
| 3 | 60 MIN - 8H À 18H - MAR JEU |
| 3 | 9H à 12H - LUNDI - 15 AVR au 15 NOV |
| 3 | HANDICAPÉS - DÉBARCADÈRE (Bleu) |
| 3 | MAR JEU SAM |
| 3 | REMORQUAGE À VOS FRAIS |
| 3 | SORTIE DE GARAGE |
| 2 | 13H À 17H MAR JEU 15 AVR - 15 NOV |
| 2 | 50 MÈTRES |
| 2 | 8H À 17H LUNDI JEUDI 3 MÈTRES |
| 2 | 8H À 18H LUN MER VEN |
| 2 | 8H À 19H MAR JEU |
| 2 | 9H à 12H - LUNDI - 15 AVR au 15 NOV - ENTRETIEN |
| 2 | ARRÊT D'AUTOBUS 05H30 À 10H00 LUNDI À VENDREDI |
| 2 | ARRÊT D'AUTOBUS LUNDI À VENDREDI |
| 2 | EXCEPTÉ AUTOBUS SCOLAIRE |
| 2 | LUN MER VEN |
| 2 | POUR LES EMPLOYÉS SEULEMENT |
| 2 | SORTIE |
| 2 | STAT MUNICIPAL (ANCIEN) |
| 2 | STAT MUNICIPAL (NOUVEAU) |
| 2 | VISITEURS 30 MIN MAX |
| 1 | 10 MIN |
| 1 | 13H À 16H - JEUDI - 15 AVR - 15 NOV |
| 1 | 13H À 17H LUN MER VEN 15 AVR - 15 NOV |
| 1 | 15 MIN LUN À VEN |
| 1 | 15NOV - 15AVRIL |
| 1 | 18H À 24H MAR JEU |
| 1 | 30 MIN |
| 1 | 7H à 12H MARDI |
| 1 | 8H À 12H MAR JEU |
| 1 | 8H À 12H MAR JEU 13H À 18H LUN MER VEN |
| 1 | 8H à 12H - MERCREDI |
| 1 | 9H À 12H - MARDI - 15 AVR AU 15 NOV - ENTRETIEN |
| 1 | 9H à 11H - LUNDI - ENTRETIEN |
| 1 | 9H00 à 12H00 MARDI |
| 1 | ARRÊT - D'AUTOBUS |
| 1 | ARRÊT D'AUTOBUS 5H30 À 9H - 14H30 À 18H - LUNDI À VENDREDI |
| 1 | Espace réservé - Directeur Sécurité publique |
| 1 | MAR JEU 8H À 12H LUN MER VEN 14H À 17H |
| 1 | STATIONNEMENT RESERVE USAGERS CENTRE SPORTIF R.D.P. |
| 1 | ZONE D'ATTENTE POUR AUTOBUS DE LA STCUM SEULEMENT |

</details>

## Reproduction

Prototype scripts (standard-library Python, not shipped): `corpus.py <extract.csv>` builds
the parse, `classify.py` assigns classification and families, `make_report.py` renders
this file. The corpus is rebuilt from a fresh SIGNALEC extract; counts must come from the
extract, not from SPEC/GLOSSARY prose (which record a different snapshot). The extract
is fetched on demand (POST /dataset/refresh in the server, or corpus.py <extract.csv>);
this corpus was built from the 2026-12-07 download, so a later run may contain more texts.
