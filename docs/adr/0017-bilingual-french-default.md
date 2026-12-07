# The first release is bilingual, French default

The source signs are French, the market is Montreal, and the PRD's own users include tourists and outsiders — but the PRD is written entirely in English and the prototype has no localization at all.

**Decision:** the first release ships in **French and English**, following the system language and falling back to French. All UI strings live in Compose resources; nothing is hard-coded. The computed rule summary is rendered per locale from the structured rule. The verbatim sign panels stay in French, because that is what is physically on the pole, with an English gloss where the summary needs one. The store listing, screenshots, notification text and permission prompts exist in both languages.

**Consequences:** every surface is localized, including notification actions, coverage notices, the snow banner and the legal disclaimer; the disclaimer must be reviewed in both languages, not machine-translated. Date and time formatting follows the locale, while rule evaluation stays in `America/Toronto`. French is the source of truth for rule text; English is a translation layer over the same structured data. Adding a string without a French and English value is a build error, not a review comment.

**Rejected:** French only (shuts out anglophone residents and the tourist use case); English only (wrong for the market and the posted signs); English first with French after beta (turns localization into a retrofit across every string, notification and store asset).
