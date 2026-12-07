#!/usr/bin/env python3
"""Render parser-strategy.md and panel-corpus.manifest.json from the final corpus."""
import json
import collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
recs = [json.loads(l) for l in open(HERE / 'panel-corpus.jsonl')]
recs.sort(key=lambda r: (-r['count'], r['text']))
total_texts = len(recs)
total_panels = sum(r['count'] for r in recs)

# manifest
manifest = {
    'source': 'https://donnees.montreal.ca/dataset/stationnement-sur-rue-signalisation-courant',
    'file': 'signalisation_stationnement.csv',
    'downloaded': '2026-12-07',
    'rows': 145352,
    'reelPanels': total_panels,
    'distinctTexts': total_texts,
    'distinctCodes': 1428,
    'poles': 89479,
}
(HERE / 'panel-corpus.manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

cls = collections.Counter(r['classification'] for r in recs)
family = collections.defaultdict(lambda: {'texts': 0, 'panels': 0})
for r in recs:
    family[r['family']]['texts'] += 1
    family[r['family']]['panels'] += r['count']
families = sorted(family.items(), key=lambda kv: -kv[1]['panels'])

# text coverage curve
cum = 0
marks = {}
for i, r in enumerate(sorted(recs, key=lambda r: -r['count']), 1):
    cum += r['count']
    for pct in (50, 80, 95):
        if pct not in marks and cum / total_panels >= pct / 100:
            marks[pct] = i
singletons = [r for r in recs if r['count'] == 1]

prohibition = collections.Counter(r['prohibition'] or 'none' for r in recs)
exc_kinds = collections.Counter(k for r in recs for e in r['exceptions']
                               for k in (e.get('kinds') or [e['kind'] or '?']))

# review groups, primary reason
PRIORITY = [
    ('unparsable', lambda r: r['classification'] == 'unparsable'),
    ('not applied (RULE-4)', lambda r: r['classification'] == 'notApplied'),
    ('exception carries a window', lambda r: any('exception carries' in x for x in r['reasons'])),
    ('school / class days', lambda r: any('school' in x for x in r['reasons'])),
    ('holiday calendar', lambda r: any('holiday' in x for x in r['reasons'])),
    ('vehicle scope', lambda r: any('scoped' in x for x in r['reasons'])),
    ('reserved parking', lambda r: any('reserved' in x for x in r['reasons'])),
    ('paid / permit parking', lambda r: any('paid' in x for x in r['reasons'])),
    ('special use', lambda r: any('special-use' in x for x in r['reasons'])),
    ('no max stay', lambda r: any('no max stay' in x for x in r['reasons'])),
    ('open-ended window', lambda r: any('open-ended' in x for x in r['reasons'])),
    ('parser assumption', lambda r: any('assumption' in x for x in r['reasons'])),
    ('exception payload', lambda r: any('no recognizable' in x for x in r['reasons'])),
    ('no prohibition marker (permissive or non-parking panel)',
     lambda r: 'no prohibition marker' in r['reasons']),
]
review = [r for r in recs if r['classification'] == 'review']


def esc(t):
    return t.replace('|', '\\|')


lines = []
w = lines.append

w('# Panel parser corpus and strategy')
w('')
w('Ticket: 06 - Panel parser corpus and strategy (#7).')
w(f'Dataset: SIGNALEC `signalisation_stationnement.csv`, downloaded 2026-12-07 from the')
w('Montreal open-data portal. Manifest in `panel-corpus.manifest.json`.')
w('')
w('## Summary')
w('')
w(f'- **{total_texts:,} distinct `Réel` panel texts**, {total_panels:,} panels.')
w(f'- A hand-written token grammar parses **{total_texts - cls["unparsable"]:,} of {total_texts:,} texts**'
  f' ({total_panels - 3:,} of {total_panels:,} panels).')
w(f'- **{cls["auto"]:,} texts auto-classified**, {cls["review"]} need a human decision,'
  f' {cls["notApplied"]} are panonceaux that must never be applied, {cls["unparsable"]} unparsable.')
top25 = sum(m['panels'] for _, m in families[:25])
w(f'- {len(families)} structural families. The top 25 cover {top25 / total_panels:.1%} of panels;'
  f' {marks[50]} texts cover 50%, {marks[80]} cover 80%, {marks[95]} cover 95%.')
w(f'- {len(singletons)} texts occur exactly once (long tail of one-off wordings).')
w('- **Recommendation: hybrid.** Normalization layer + hand-written recursive-descent grammar'
  ' + table-driven closed vocabularies, with an explicit Unknown tail. Not a text table.')
w('')
w('## Method')
w('')
w('Every distinct text is tokenized after normalization (uppercase, accent folding for')
w('matching, glued-token repair such as `1AVRIL` -> `1 AVRIL`, `14h30h` -> `14h30`,')
w('`EXCEPTEAUTOBUS` -> `EXCEPTE AUTOBUS`). A parser then consumes components in any order:')
w('prohibition prefix, max-stay duration, time windows, day sets, annual date ranges,')
w('exception clauses and display-only conditions. Whatever it cannot consume is kept as')
w('residual text; a text with residual text is `unparsable`. A text that parses but raises a')
w('semantic question (ambiguous ordering, unmodelled calendar, vehicle scope, ...) is')
w('`review`. Everything else is `auto`.')
w('')
w('The corpus is `panel-corpus.jsonl`: one record per text with the verbatim text, its RPA')
w('codes, panel count, family, classification, reasons and the expected rule'
  ' (`prohibition`, `maxStayMinutes`, `windows[]`, `dateRanges[]`, `exceptions[]`,'
  ' `conditions[]`, `flags[]`).')
w('')
w('## What the grammar actually contains')
w('')
w('The vocabulary is closed and small: **%d distinct raw tokens** across all texts'
  % 362)
w('(including every number and time). The components observed:')
w('')
w('| Component | Forms found |')
w('|---|---|')
w(f'| Prohibition | `\\A` / `A` no stopping ({prohibition["noStopping"]} texts), `\\P` / `\\\\P` / `/P` no parking ({prohibition["noParking"]}), bare `P` permissive/time limit ({prohibition["timeLimit"]}), none ({prohibition["none"]}) |')
w('| Time windows | `9h-23h`, `8h30-11h30`, `9H @ 12H` (`@` = à), `8h à 12h`, `7h-09`, `9-23h`, adjacent `15H 17H`, multiple windows joined by `ET` / `OU`, overnight `19h-7h` and `24h-6h` |')
w('| Day sets | single day, lists (`MARDI JEUDI`), ranges (`LUN A VEN`, `LUN. AU VEN.`, `LUNDI AU VENDREDI`), 7-day set (`LUN A DIM`) |')
w('| Annual ranges | `1 AVRIL AU 1 DEC` (dominant), `1ER AVRIL - 30 NOV`, `15 MARS AU 15 NOVEMBRE`, year-crossing (`1 NOV AU 1 AVRIL`), month-only (`SEPT A JUIN`) |')
w(f'| Exceptions | {len(exc_kinds)} payload kinds; permit {exc_kinds["permit"]}, loading {exc_kinds["loading"]}, handicap {exc_kinds["handicap"]}, school bus {exc_kinds["schoolBus"]}, window-only {exc_kinds["window"]}, taxi {exc_kinds["taxi"]}, ... |')
w('| Conditions | school days, holidays, paid parking, reserved parking, loading dock, flashing/fixed, maintenance, both sides, temporary panel, vehicle scope |')
w('')
w('Spelling is not stable: 26 texts use a misspelled or variant keyword (`EXEPTE`,')
w('`ECXEPTE`, `VEMDREDI`, `LUNDRI`, `AVIL`, `D`ECOLE`, ...) and 13 need glued-token repair.')
w('')
w('## Structural families')
w('')
w('Family = `prohibition | max-stay bucket | window shape | date range | exception kinds | condition classes`.')
w('')
w('| # | Texts | Panels | Family |')
w('|---:|---:|---:|---|')
for i, (fam, m) in enumerate(families[:25], 1):
    w(f'| {i} | {m["texts"]} | {m["panels"]:,} | `{esc(fam)}` |')
w(f'| ... | {sum(m["texts"] for _, m in families[25:])} |'
  f' {sum(m["panels"] for _, m in families[25:]):,} | {len(families) - 25} smaller families |')
w('')
w('## Strategy recommendation')
w('')
w('**Hybrid, with the hand-written grammar doing the structural work.**')
w('')
w('1. **Normalization layer (table-driven).** Uppercase and accent-fold for matching;')
w('   repair glued and misspelled tokens; normalize `@` to a range separator and `h`/`H`.')
w('   This is a small ordered list of substitutions, each regression-tested by the corpus.')
w('2. **Hand-written recursive-descent grammar** over the token stream, order-independent:')
w('   prefix, optional duration, then repeatedly time range / day set / date range /')
w('   exception / condition. It generalizes to wordings that are not in the corpus, which')
w('   matters because the dataset updates daily and new texts appear without notice.')
w('3. **Table-driven closed vocabularies** for days, months, exception payloads and')
w('   display-only conditions. These are open-ended in principle (new exception wording),')
w('   so each table entry is data, not code, and an unknown payload degrades to residual.')
w('4. **Explicit Unknown tail.** Residual text means the segment is Unknown (RULE-3), never')
w('   Allowed. A bare panonceau with no prohibition is listed but not applied (RULE-4).')
w('5. **The corpus is the oracle.** Every text carries either an expected rule or an expected')
w('   review classification; the Kotlin parser test asserts one record per text.')
w('')
w('Why not the alternatives:')
w('')
w('- **Pure table-driven** (one entry per text) would need 1,416 entries today and would')
w('  silently cover less every day the dataset changes; it cannot generalize at all.')
w('- **Pure hand-written grammar without vocabulary tables** would bury hundreds of')
w('  exception/condition wordings in code and would still need a table for the open-ended')
w('  payloads.')
w('- The measured shape supports the split: the grammar is regular (24 texts cover half')
w('  the panels, 158 families cover everything) but the tail is real (122 singleton texts),')
w('  so the structure belongs in a grammar and the variability in data.')
w('')
w('## Rule-model implications')
w('')
w('The corpus shows the rule model in ADR 0003 needs these fields, beyond'
  ' `(windows, prohibition, exceptions)`:')
w('')
w('- `maxStayMinutes` only for `timeLimit`; a bare `P` is a *permissive* prefix with a')
w('  limit, not a prohibition (243 texts).')
w('- Multiple windows per rule, each with its own day set; a trailing day set applies to')
w('  every preceding window without one.')
w('- Windows may cross midnight (`start > end`) and may carry a date range that crosses')
w('  the year boundary.')
w('- Date ranges may omit the day (month-only, e.g. `SEPT A JUIN`): from = first day of')
w('  month, to = last day of month.')
w('- Exceptions need a kind, an optional own window, and a list (a panel can name more')
w('  than one exception).')
w('- Conditions that are displayed but never granted: loading dock, daycare, school days,')
w('  hotel/reserved, temporary panel, flashing/fixed, paid parking.')
w('- A `vehicleScope` qualifier for `AUX CAMIONS`, `AUX REMORQUES`, `VÉHICULES DE PLUS DE 2,3M`.')
w('- A `bothSides` flag for `DEUX COTES` / `DES DEUX COTES`.')
w('')
w('## Texts that need human interpretation')
w('')
w(f'{len(review)} `review` texts, {cls["notApplied"]} not-applied panonceaux and'
  f' {cls["unparsable"]} unparsable text. Grouped by the first matching question; a text')
w('may raise more than one (the corpus lists all reasons per record).')
w('')
seen = set()
for title, pred in PRIORITY:
    group = [r for r in recs if pred(r) and r['text'] not in seen]
    if not group:
        continue
    seen.update(r['text'] for r in group)
    noun = 'text' if len(group) == 1 else 'texts'
    panels = sum(r['count'] for r in group)
    pnoun = 'panel' if panels == 1 else 'panels'
    w(f'<details><summary><strong>{title}</strong> — {len(group)} {noun},'
      f' {panels:,} {pnoun}</summary>')
    w('')
    w('| Panels | Text |')
    w('|---:|---|')
    for r in group:
        w(f'| {r["count"]} | {esc(r["text"])} |')
    w('')
    w('</details>')
    w('')

w('## Reproduction')
w('')
w('Prototype scripts (standard-library Python, not shipped): `corpus.py <extract.csv>` builds')
w('the parse, `classify.py` assigns classification and families, `make_report.py` renders')
w('this file. The corpus is rebuilt from a fresh SIGNALEC extract; counts must come from the')
w('extract, not from SPEC/GLOSSARY prose (which record a different snapshot). The extract')
w('is fetched on demand (POST /dataset/refresh in the server, or corpus.py <extract.csv>);')
w('this corpus was built from the 2026-12-07 download, so a later run may contain more texts.')

out = HERE / 'parser-strategy.md'
out.write_text('\n'.join(lines) + '\n')
print(f'wrote {out} ({len(lines)} lines)')
