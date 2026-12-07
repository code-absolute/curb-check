# Arrow codes must be calibrated before rules attach to a side

About 40% of `Réel` panels (47,581 of 118,971) carry a directional arrow. `FLECHE_PAN` values `2` and `3` are complementary: 8,345 poles carry both, and 8,227 of those carry a **different rule on each code**. At pole 3452 in Ville-Marie, code `2` is `\P 9h-23h EXCEPTE S3R` (permit-only) and code `3` is `P 02h 08h-18h LUN. AU VEN.` (two-hour limit). Guessing the mapping does not degrade gracefully: it swaps a permit zone with a time-limit zone.

No published source maps the codes to left and right. The dataset page, the RPA/RTP files, the visual catalogue and the shapefile bundle were all checked.

**Decision:** the arrow mapping is a **release gate**. Before the first release, calibrate `2` and `3` against a field sample (or Street View) of poles whose two panels visibly point in opposite directions, and confirm the mapping is consistent city-wide. Each panel then attaches to the adjacent curb segment on the side its arrow indicates. Legacy and rare codes (`8`, `22`, `10`, `11`, `1`, `4`, `5`, about 1,031 panels) stay Unknown. If calibration cannot establish the mapping, every arrow-governed stretch is Unknown — the pipeline never guesses a side.

**Consequences:** the pipeline needs the pole's side and along-street direction from the road geometry to turn an arrow code into an adjacent segment. The calibrated mapping is a versioned pipeline fact, re-checked when the inventory changes. Two panels on one pole can legitimately attach to opposite adjacent segments, so rule attachment is per panel, not per pole. The calibration result and sample must be recorded so a future maintainer can audit it.

**Rejected:** shipping an assumed convention with a "lower confidence" label (systematically wrong at 8,227 poles, and the label does not stop the wrong answer reading as fact); applying both rules to both adjacent segments (wrong in both directions at a two-rule pole); marking all arrow-governed curb Unknown without attempting calibration (honest, but needlessly discards 40% of the inventory).

## Calibration result (2026-12-07)

Calibrated against Street View at poles carrying exactly one `2` panel and one `3` panel with different rules (tracked in [issue #8](https://github.com/code-absolute/curb-check/issues/8)):

| Pole | Borough | Where | code `2` panel | code `3` panel | observed |
|---|---|---|---|---|---|
| 124977 | Ville-Marie | Av. De Lorimier | `\A EN TOUT TEMPS` | `\P EXCEPTE LIVRAISON (EN TOUT TEMPS)` | `2` = left, `3` = right |
| 17927 | Le Plateau-Mont-Royal | Rue Saint-Dominique | `\P 9h-17h` | `\P EN TOUT TEMPS` | `2` = left, `3` = right |
| 82897 | Le Sud-Ouest | Boulevard Monk | `\P 08h-19h` | `P 15 min` | `2` = left, `3` = right |

"Left/right" is as seen facing the sign, from a driver approaching it. The rule pairs covered prohibition vs delivery-only, two permit windows, and permit-window vs time limit, so the mapping follows the code and not the rule text. **`2` is the left-pointing arrow and `3` the right-pointing arrow**; a panel attaches to the adjacent curb segment its arrow points to.

Codes `8`, `22`, `10`, `11`, `5` and `1` remain uncalibrated, and their segments stay Unknown (SPEC RULE-5); any new code is Unknown until calibrated. The 2026-12-07 extract has 119,017 `Réel` panels on 89,479 poles, with 8,344 poles carrying both `2` and `3` (8,241 of them with different rules); the counts drift daily, so re-check the mapping when the inventory changes.
