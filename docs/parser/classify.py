#!/usr/bin/env python3
"""Classify the parsed corpus into auto / review / notApplied / unparsable
and group the texts into structural grammar families."""
import json
import unicodedata
import collections
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD', (s or '').upper())
                   if unicodedata.category(c) != 'Mn')


SCOPE = {'AUX CAMIONS', 'AUX REMORQUES', 'AUX AUTOBUS',
         'CARAVANE HABITATION MOTORISEE VEHICULE RECREATIF',
         'VÉHICULES DE PLUS DE 2,3M'}
PAID = {'STATIONNEMENT TARIFÉ', 'PARCOMÈTRE', 'TARIFE', 'VIGNETTE OBLIGATOIRE',
        'HORAIRE DE STATIONNEMENT TARIFE', 'PARCOJOUR', 'STATIONNEMENT PAYANT',
        'VIGNETTE'}
SCHOOL = {"JOURS D'ECOLE", 'JOURS DE CLASSE'}
HOLIDAY = {'SABBAT ET JOURS DE FÊTE'}
SPECIAL = {'DEBARCADERE', 'VELO', 'EN FILE', 'ANGLE', 'RESERVE AUTOBUS',
           'POMPIER', 'URGENCE', 'CENTRE DU STATIONNEMENT', "D'ICI AU COIN",
           'RAPPEL', 'FLÈCHE SEULEMENT', 'PANONCEAU'}
RESERVED = {'RÉSERVÉ', 'RESERVE'}
MAINT = {'ENTRETIEN'}
FLASH = {'CLIGNOTANT', 'FIXE'}


def cond_class(conds):
    c = {fold(x) for x in conds}
    tags = []
    if c & {fold(x) for x in SCOPE}: tags.append('scope')
    if c & {fold(x) for x in PAID}: tags.append('paid')
    if c & {fold(x) for x in SCHOOL}: tags.append('school')
    if c & {fold(x) for x in HOLIDAY}: tags.append('holiday')
    if c & {fold(x) for x in RESERVED} or any(x.startswith('RESERVE') for x in c):
        tags.append('reserved')
    if c & {fold(x) for x in MAINT}: tags.append('maintenance')
    if c & {fold(x) for x in FLASH}: tags.append('flashing')
    if c & {fold(x) for x in SPECIAL}: tags.append('special')
    return tags


def classify(r):
    c = {fold(x) for x in r['conditions']}
    if r['residual']:
        return 'unparsable', ['residual text: ' + ' '.join(r['residual'])]
    reasons = []
    if r['prohibition'] is None:
        if 'PANONCEAU' in c:
            return 'notApplied', ['bare panonceau: listed but never applied (RULE-4)']
        reasons.append('no prohibition marker')
    if r['prohibition'] == 'timeLimit' and not r['maxStayMinutes']:
        reasons.append('permissive/special parking panel with no max stay')
    if any(w['start'] and not w['end'] for w in r['windows']):
        reasons.append('open-ended time window')
    if any(e['start'] or e['days'] or e['dateRange'] for e in r['exceptions']):
        reasons.append('exception carries a window: rule-vs-exception order ambiguous')
    if any(e['kind'] is None for e in r['exceptions']):
        reasons.append('exception with no recognizable payload')
    tags = cond_class(r['conditions'])
    if 'scope' in tags: reasons.append('rule is scoped to a vehicle class')
    if 'paid' in tags: reasons.append('paid/permit parking not modelled')
    if 'school' in tags: reasons.append('school/class day calendar not modelled')
    if 'holiday' in tags: reasons.append('holiday calendar not modelled (ADR 0024)')
    if 'reserved' in tags: reasons.append('reserved parking: who may park must be decided')
    if 'special' in tags: reasons.append('special-use panel')
    if r['flags']:
        reasons += [f'parser assumption: {f}' for f in r['flags']]
    return ('review' if reasons else 'auto'), reasons


def family(r):
    stay = r['maxStayMinutes']
    stay_b = 'none' if not stay else ('<=30' if stay <= 30 else '31-60' if stay <= 60
                                    else '61-120' if stay <= 120 else '>120')
    shapes = [w for w in r['windows']]
    if not shapes:
        shape = 'allTimes'
    elif len(shapes) > 1:
        shape = 'multi'
    elif shapes[0]['start'] and shapes[0]['days']:
        shape = 'time+days'
    elif shapes[0]['start']:
        shape = 'time'
    elif shapes[0]['days']:
        shape = 'days'
    else:
        shape = 'windowOnly'
    exc = '+'.join(sorted({k for e in r['exceptions'] for k in (e.get('kinds') or [e['kind'] or '?'])})) or 'none'
    tags = '+'.join(cond_class(r['conditions'])) or 'plain'
    date = 'date' if r['dateRanges'] else 'nodate'
    return f"{r['prohibition'] or 'none'}|{stay_b}|{shape}|{date}|exc:{exc}|{tags}"


def main():
    recs = [json.loads(l) for l in open(HERE / 'panel-corpus.jsonl')]
    for r in recs:
        r['classification'], r['reasons'] = classify(r)
        r['family'] = family(r)

    with open(HERE / 'panel-corpus.jsonl', 'w') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    # ---- summary -------------------------------------------------------
    total_texts, total_panels = len(recs), sum(r['count'] for r in recs)
    print(f'{total_texts} texts / {total_panels} panels')
    cls = collections.Counter()
    for r in recs:
        cls[r['classification']] += 1
    print('classification (texts):', dict(cls))
    print()
    fams = collections.defaultdict(lambda: {'texts': 0, 'panels': 0})
    for r in recs:
        fams[r['family']]['texts'] += 1
        fams[r['family']]['panels'] += r['count']
    print(f'{len(fams)} structural families')
    ordered = sorted(fams.items(), key=lambda kv: -kv[1]['panels'])
    covered = 0
    for i, (fam, m) in enumerate(ordered[:25], 1):
        covered += m['panels']
        print(f'{i:2d}. {m["texts"]:4d} texts {m["panels"]:6d} panels  {fam}')
    print(f'top 25 families cover {covered}/{total_panels} panels '
          f'({covered/total_panels:.1%})')
    singles = [f for f, m in fams.items() if m['texts'] == 1]
    print(f'singleton families: {len(singles)} covering '
          f'{sum(fams[f]["panels"] for f in singles)} panels')

    # number of distinct texts needed to hit 50/80/95% of panels
    cum = 0
    for i, r in enumerate(sorted(recs, key=lambda r: -r['count']), 1):
        cum += r['count']
        if cum / total_panels >= 0.5 and 'n50' not in locals():
            n50 = i
        if cum / total_panels >= 0.8 and 'n80' not in locals():
            n80 = i
        if cum / total_panels >= 0.95 and 'n95' not in locals():
            n95 = i
    print(f'texts covering 50% of panels: {n50}; 80%: {n80}; 95%: {n95}')

    rev = [r for r in recs if r['classification'] == 'review']
    reason_counts = collections.Counter(rs for r in rev for rs in r['reasons'])
    print()
    print('review reasons:')
    for k, v in reason_counts.most_common():
        print(f'{v:5d}  {k}')


if __name__ == '__main__':
    main()
