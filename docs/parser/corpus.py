#!/usr/bin/env python3
"""Build the golden corpus of distinct Reel panel texts.

Reads the SIGNALEC extract, parses every distinct DESCRIPTION_RPA with a
hand-written token grammar, and writes panel-corpus.jsonl plus a summary.

The grammar records every component it recognizes and leaves anything it
does not understand as residual text. A text is `parsed` only when the
residual is empty after normalization.
"""
import csv
import json
import re
import sys
import collections
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'signalisation_stationnement.csv'

# --------------------------------------------------------------------------
# Vocabulary
# --------------------------------------------------------------------------

DAYS = {
    'LUN': 'MON', 'LUNDI': 'MON', 'LUNDRI': 'MON',
    'MAR': 'TUE', 'MARDI': 'TUE',
    'MER': 'WED', 'MERCREDI': 'WED',
    'JEU': 'THU', 'JEUDI': 'THU',
    'VEN': 'FRI', 'VENDREDI': 'FRI', 'VEMDREDI': 'FRI',
    'SAM': 'SAT', 'SAMEDI': 'SAT',
    'DIM': 'SUN', 'DIMANCHE': 'SUN',
}
DAY_ORDER = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']

MONTHS = {
    'JANV': 1, 'JANVIER': 1,
    'FEV': 2, 'FÉVR': 2, 'FEVR': 2, 'FÉVRIER': 2, 'FEVRIER': 2,
    'MARS': 3,
    'AVR': 4, 'AVIL': 4, 'AVRIL': 4, 'AVRILS': 4,
    'MAI': 5,
    'JUIN': 6,
    'JUIL': 7, 'JUILLET': 7,
    'AOUT': 8, 'AOÛT': 8,
    'SEPT': 9, 'SEPTEMBRE': 9,
    'OCT': 10, 'OCTOBRE': 10,
    'NOV': 11, 'NOVEMBRE': 11,
    'DEC': 12, 'DÉC': 12, 'DECEMBRE': 12, 'DÉCEMBRE': 12,
}

FILLER_WORDS = {
    'ET', 'OU', 'X', 'SEULEMENT', 'A', 'À', 'AU', 'AUX', 'DU', 'DE', 'LE', 'LA', 'LES',
    'DES', 'EN', 'D', 'L', 'H', 'HEURES', 'HEURE', 'SUR', 'DANS', 'ER',
}
FILLER_PUNCT = {'-', '@', ',', ';', ':', '(', ')', '.', '...', '\\', '/', '|'}

# Longest first.
CONDITION_PHRASES = [
    "SABBAT ET JOURS DE FÊTE", "SABBAT ET JOURS DE FETE",
    "JOURS D'ECOLE", "JOURS D'ÉCOLE", "JOURS D`ECOLE", "JOURS D'ECOLES", "JOURS D'ÉCOLÉS",
    'JOURS DE CLASSE',
    'TEMPORAIRE - PANNEAU', 'TEMPORAIRE - PLANCHE',
    'REMORQUAGE À VOS FRAIS', 'REMORQUAGE A VOS FRAIS',
    'STATIONNEMENT TARIFÉ', 'STATIONNEMENT TARIFE',
    'HORAIRE DE STATIONNEMENT TARIFE',
    'VIGNETTE OBLIGATOIRE',
    'DEUX CÔTÉS', 'DEUX COTES',
    'DU CÔTÉ DROIT', 'DU COTE DROIT',
    'AU CLIGNOTANT', 'CLIGNOTANT', 'FIXE',
    'DÉBARCADÈRE', 'DEBARCADÈRE',
    'GARDERIE SEULEMENT', 'GARDERIE',
    'ÉCOLE SEULEMENT', 'ECOLE SEULEMENT',
    'RÉSERVÉ HOTEL', 'RESERVE HOTEL', 'RÉSERVÉ AUTOBUS', 'RESERVE AUTOBUS',
    'EN FILE', 'ANGLE', 'SILHOUETTE', 'PICTOGRAMMES', 'PICTO',
    'CHUTE À NEIGE', 'CHUTE A NEIGE',
    'PARCOMÈTRE', 'PARCOMETRE',
    'STAT MUNICIPAL', 'MUNICIPAL', 'ANCIEN', 'NOUVEAU',
    'POMPIER', 'URGENCE',
    'EN TOUT TEMPS',
    "ARRÊT D'AUTOBUS", "ARRET D'AUTOBUS", 'ARRÊT - AUTOBUS',
    "ZONE D'ATTENTE POUR AUTOBUS DE LA STCUM SEULEMENT",
    'ENTRETIEN', 'FLEXIBLE', 'ORANGE',
    'SORTIE DE GARAGE', 'SORTIE',
    'STATIONNEMENT RÉSERVÉ', 'STATIONNEMENT RESERVE',
    'STATIONNEMENT PAYANT',
    'PANNEAU', 'PLANCHE', 'PANONCEAU', 'DIRECTEUR', 'TARIFE', 'SECTEURS',
    'AUX CAMIONS', 'AUX REMORQUES', 'AUX AUTOBUS',
    'VÉHICULES DE PLUS DE 2,3M',
    'CARAVANE HABITATION MOTORISEE VEHICULE RECREATIF',
    'VÉHICULE DE PROMENADE', 'VEHICULE DE PROMENADE',
    'RÈGLEMENT 1333 STATIONNEMENT',
    'FLÈCHE SEULEMENT', "D'ICI AU COIN", 'PARCOJOUR',
    "ZONE D'AUTOBUS", "ARRÊT - D'AUTOBUS",
    'VELO', 'VÉLO',
    'STATIONNEMENT INTERDIT',
    'MÈTRES', 'M',
    'RAPPEL',
    'CENTRE DU STATIONNEMENT',
    'MAX', 'ENTRE',
    'CLINIQUE VÉTÉRINAIRE SEULEMENT',
    "USAGERS DE L'ARÉNA", "USAGERS DE L'ARENA",
    'USAGERS CENTRE SPORTIF R.D.P.',
    'ESPACE RÉSERVÉ', 'ESPACE RESERVE',
    'CAMPER TENTE ROULOTTE',
    'RÉSERVÉ', 'RESERVE',
    'BLEU',
    'SÉCURITÉ PUBLIQUE',
    'VIGNETTE',
]

EXCEPTION_PHRASES = [
    ('PICTOGRAMME AUTOBUS SCOLAIRE', 'schoolBus'),
    ('PICTOGRAMME CAMION', 'truck'),
    ('VEHICULES DU SERVICE DE LA POLICE', 'police'),
    ('VEHICULES SERVICE DE POLICE', 'police'),
    ('VÉHICULES MUNIS D\'UN PERMIS', 'permit'),
    ('VÉHICULES MUNIS D\'UNE VIGNETTE', 'permit'),
    ('VEHICULE DE LA VILLE', 'cityVehicle'),
    ('VÉHICULES COMMUNAUTO', 'carShare'),
    ('VISITEURS DE L\'ÉGLISE', 'visitors'),
    ('LIVRAISON SEULEMENT', 'loading'),
    ('GARDERIE', 'daycare'),
    ('EMPLOYÉS SEULEMENT', 'employees'),
    ('DÉTENTEURS DE PERMIS', 'permit'),
    ('SÉCURITÉ PUBLIQUE', 'police'),
    ('VEHICULES SERVICE POLICE', 'police'),
    ('PERSONNE HANDICAPÉE', 'handicap'),
    ('DÉTENTEURS PERMIS', 'permit'),
    ('COMMUNAUTO', 'carShare'),
    ('VISITEURS DE L\'EGLISE', 'visitors'),
    ('VISITEURS', 'visitors'),
    ('POUR LES EMPLOYÉS SEULEMENT', 'employees'),
    ('POUR EMPLOYÉS SEULEMENT', 'employees'),
    ('EMPLOYÉS SEULEMENT', 'employees'),
    ('ÉCOCENTRE', 'authorized'),
    ('SERVICES ET CANTINES COMMUNAUTAIRES AUTORISÉS', 'authorized'),
    ('SERVICES ET CANTINES COMMUNAUTAIRES AUTORISES', 'authorized'),
    ('VEHICULES IDENTIFIES MONTREAL LOGO VILLE', 'cityVehicle'),
    ('VISITEURS ET EMPLOYES DE LA VILLE', 'employees'),
    ('CORPS CONSULAIRES ET DIPLOMATIQUES', 'diplomatic'),
    ('CORPS CONSULAIRES', 'diplomatic'),
    ('CORPS DIPLOMATIQUE', 'diplomatic'),
    ('PICTOGRAMME VOITURE ELECTRIQUE - EN RECHARGE', 'ev'),
    ('PICTOGRAMME VOITURE ELECTRIQUE EN RECHARGE', 'ev'),
    ('PICTOGRAMME VOITURE ELECTRIQUE', 'ev'),
    ('VOITURE ELECTRIQUE - EN RECHARGE', 'ev'),
    ('VOITURE ELECTRIQUE', 'ev'),
    ('HANDICAPÉS - DÉBARCADÈRE', 'handicap'),
    ('HANDICAPES DEBARCADERE SEULEMENT', 'handicap'),
    ('HANDICAPES', 'handicap'), ('HANDICAPÉS', 'handicap'), ('HANDICAPÉE', 'handicap'),
    ('DETENTEURS DE PERMIS', 'permit'), ('DETENTEURS DE PERMIS SECTEUR XX', 'permit'),
    ('TITULAIRES DE PERMIS', 'permit'), ('TITULAIRE DE PERMIS', 'permit'),
    ('TITULAIRES PERMIS', 'permit'), ('TITULAIRE PERMIS', 'permit'),
    ('PERMIS', 'permit'), ('S3R', 'permit'), ('VIGNETTE', 'permit'),
    ('VEHICULES D\'URGENCE', 'emergency'), ('VEHICULES DE LA VILLE', 'cityVehicle'),
    ('VEHICULES MUNICIPAUX', 'cityVehicle'), ('VEHICULES MILITAIRES', 'military'),
    ('FOURGON CELLULAIRE SPVM', 'police'), ('SERVICE D\'INCENDIE', 'emergency'),
    ('EMPLOYES DE L\'EDIFICE', 'employees'), ('VISITEURS POSTE DE POLICE', 'visitors'),
    ('USAGERS DU JARDIN COMMUNAUTAIRE', 'garden'),
    ('AIRE D\'ATTENTE AUTOBUS TOURISTIQUE', 'busTourist'),
    ('AIRE D\'ATTENTE', 'waitingArea'),
    ('AUTOBUS TOURISTIQUES', 'busTourist'), ('AUTOBUS TOURISTIQUE', 'busTourist'),
    ('AUTOBUS SCOLAIRES', 'schoolBus'), ('AUTOBUS SCOLAIRE', 'schoolBus'),
    ('AUTOBUS', 'bus'), ('MOTOS - MOTOCYCLES', 'motorcycle'),
    ('MOTOCYCLES', 'motorcycle'), ('MOTOS', 'motorcycle'), ('MOTORISEE', 'motorized'),
    ('TAXIS', 'taxi'), ('TAXI', 'taxi'), ('LIVRAISON', 'loading'),
    ('BICYCLETTE', 'bicycle'), ('CAMION', 'truck'), ('COMMUNAUTO', 'carShare'),
    ('VEHICULES AUTORISES', 'authorized'), ('STM', 'transit'),
    ('DEBARCADERE', 'loadingDock'), ('DÉBARCADÈRE', 'loadingDock'),
]

# --------------------------------------------------------------------------
# Normalization
# --------------------------------------------------------------------------

def fold(s):
    """Uppercase, accent-free form used for matching only."""
    return ''.join(c for c in unicodedata.normalize('NFD', s.upper())
                   if unicodedata.category(c) != 'Mn')


def normalize(text):
    s = text.strip().upper().replace('’', "'").replace('`', "'")
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'(\d{1,2}[Hh]\d{2})[Hh]', r'\1', s)          # 14h30h -> 14h30
    s = re.sub(r'EXCEPT[EÉ](?=[A-Z])', 'EXCEPTE ', s)         # EXCEPTEAUTOBUS
    s = re.sub(r'\b1EXCEPT[EÉ]\b', 'EXCEPTÉ', s)              # 1EXCEPTÉ LIVRAISON
    s = re.sub(r'\bET(?=\d)', 'ET ', s)                       # ET15H -> ET 15H
    s = re.sub(r'\b(1ER|1er)\s*(?=[A-Z])', '1ER ', s)
    s = re.sub(r'(\d)\s*(?=(?:AVRIL|DEC|DÉC|NOV|MAI|OCT|JUIN|MARS)\b)', r'\1 ', s)  # 1AVRIL
    s = re.sub(r'(AVRIL|DEC|DÉC|NOV|MAI|OCT|JUIN|MARS|SEPT)(?=(?:AU|A)\b)', r'\1 ', s)  # AVRILAU
    s = re.sub(r'(LUNDI|MARDI|MERCREDI|JEUDI|VENDREDI|SAMEDI|DIMANCHE)(?=\d)', r'\1 ', s)
    return s


TOKEN_RE = re.compile(r"""
    (?P<time>\d{1,2}\s*[Hh](?![A-Za-zÀ-ÿ])(?:\d{1,2})?)
  | (?P<min>\d{1,3}\s*MIN(?:UTES?)?)
  | (?P<num>\d+)
  | (?P<word>[A-Za-zÀ-ÿ']+)
  | (?P<punct>[^\sA-Za-zÀ-ÿ0-9])
""", re.X)


def tokenize(text):
    return [(m.lastgroup, m.group()) for m in TOKEN_RE.finditer(text)]


def parse_time(tok):
    m = re.match(r'(\d{1,2})\s*[Hh]\s*(\d{1,2})?', tok)
    h = int(m.group(1))
    mi = int(m.group(2)) if m.group(2) else 0
    return h, mi


def fmt_time(hm):
    return f'{hm[0]:02d}:{hm[1]:02d}'


def expand_day_range(first, last):
    out = []
    i = DAY_ORDER.index(first)
    stop = DAY_ORDER.index(last)
    while True:
        out.append(DAY_ORDER[i])
        if i == stop:
            break
        i = (i + 1) % 7
        if len(out) > 7:
            break
    return out


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------

class Parser:
    def __init__(self, text):
        self.text = text
        self.toks = tokenize(normalize(text))
        self.i = 0
        self.rule = {
            'prohibition': None, 'maxStayMinutes': None,
            'windows': [], 'dateRanges': [], 'exceptions': [],
            'conditions': [], 'flags': [],
        }
        self.residual = []
        self.notes = []

    # -- helpers ----------------------------------------------------------
    def peek(self, k=0):
        j = self.i + k
        return self.toks[j] if j < len(self.toks) else (None, None)

    def kind(self, k=0):
        return self.peek(k)[0]

    def val(self, k=0):
        return self.peek(k)[1]

    def up(self, k=0):
        v = self.val(k)
        return v.upper() if v else v

    def take(self, n=1):
        got = self.toks[self.i:self.i + n]
        self.i += n
        return got

    def _joined(self):
        """True when this component is joined to the previous one by ET/OU."""
        if self.i == 0:
            return False
        k, v = self.toks[self.i - 1]
        return k == 'word' and v.upper() in {'ET', 'OU'}

    def at_day(self, k=0):
        return self.kind(k) == 'word' and fold(self.up(k)) in DAYS

    def at_month(self, k=0):
        return self.kind(k) == 'word' and fold(self.up(k)) in MONTHS

    def is_range_sep(self, k=0):
        if self.kind(k) == 'punct' and self.val(k) in {'-', '@'}:
            return True
        return self.kind(k) == 'word' and self.up(k) in {'A', 'À', 'AU', 'ET', 'OU'}

    # -- components -------------------------------------------------------
    def match_prefix(self):
        had_slash = False
        while self.kind() == 'punct' and self.val() in {'\\', '/'}:
            had_slash = True
            self.take()
        if self.kind() != 'word':
            return False
        w = self.up()
        if w == 'A':
            self.take()
            self.rule['prohibition'] = 'noStopping'
            return True
        if w == 'P':
            self.take()
            # 'P\' is a misplaced backslash: no parking
            if had_slash or (self.kind() == 'punct' and self.val() in {'\\', '/'}):
                self.rule['prohibition'] = 'noParking'
            else:
                self.rule['prohibition'] = 'timeLimit'
            return True
        if w in {'ARRET', 'ARRÊT'}:
            save = self.i
            self.take()
            if self.up() == 'INTERDIT':
                self.take()
                self.rule['prohibition'] = 'noStopping'
                return True
            self.i = save
        return False

    def _skip_date_glue(self):
        n = 0
        while self.kind(n) == 'punct' and self.val(n) == '.':
            n += 1
        return n

    def _read_date_point(self):
        """NUM [ER] MONTH or MONTH. Returns (month, day) or None."""
        save = self.i
        if self.kind() == 'num':
            n = int(self.val())
            self.take()
            if self.up() == 'ER':
                self.take()
            if self.at_month():
                m = MONTHS[fold(self.up())]
                self.take()
                return {'month': m, 'day': n}
            self.i = save
            return None
        if self.at_month():
            m = MONTHS[fold(self.up())]
            self.take()
            return {'month': m, 'day': None}
        return None

    def match_date(self):
        save = self.i
        while self.up() in {'DU', 'DE', 'LE'}:
            self.take()
        p1 = self._read_date_point()
        if p1 is None:
            self.i = save
            return False
        self.i += self._skip_date_glue()
        if not self.is_range_sep():
            self.i = save
            return False
        self.take()
        while self.up() in {'DU', 'DE', 'LE'}:
            self.take()
        p2 = self._read_date_point()
        if p2 is None:
            self.i = save
            return False
        self.rule['dateRanges'].append({'from': p1, 'to': p2})
        return True

    def match_interval(self):
        """TIME DAY SEP TIME DAY (overnight interval)."""
        if self.kind() != 'time' or not self.at_day(1):
            return False
        save = self.i
        t1 = parse_time(self.val())
        self.take()
        d1 = DAYS[fold(self.up())]
        self.take()
        if not self.is_range_sep():
            self.i = save
            return False
        self.take()
        if self.kind() != 'time' or not self.at_day(1):
            self.i = save
            return False
        t2 = parse_time(self.val())
        self.take()
        d2 = DAYS[fold(self.up())]
        self.take()
        self.rule['windows'].append({
            'days': [d1, d2], 'start': fmt_time(t1), 'end': fmt_time(t2),
            'intervalDayToDay': True, '_join': self._joined(),
        })
        self.rule['flags'].append('overnight interval across days')
        return True

    def match_time_range(self):
        save = self.i
        t1 = None
        adjacent = False
        if (self.rule['prohibition'] == 'timeLimit' and self.rule['maxStayMinutes'] is None
                and not self.rule['windows']):
            # bare P: the leading time is the max stay, not a window
            if self.kind() == 'time' and self.kind(1) == 'time':
                return False
            if (self.kind() == 'time' and self.is_range_sep(1) and self.kind(2) == 'time'
                    and ((self.kind(3) == 'punct' and self.val(3) == '@')
                         or (self.kind(3) == 'word' and self.up(3) in {'A', 'À', 'AU'}))
                    and self.kind(4) == 'time'):
                return False
        if self.kind() == 'time':
            t1 = parse_time(self.val())
            self.take()
        elif (self.kind() == 'num' and len(self.val()) <= 2 and int(self.val()) <= 24
              and self.is_range_sep(1) and self.kind(2) == 'time'):
            t1 = (int(self.val()), 0)
            self.take()
        else:
            return False
        if not self.is_range_sep():
            if self.kind() == 'time':
                adjacent = True
            else:
                self.i = save
                return False
        else:
            self.take()
            while self.up() in {'DE'}:
                self.take()
        if self.kind() == 'time':
            t2 = parse_time(self.val())
            self.take()
        elif self.kind() == 'num' and len(self.val()) <= 2 and int(self.val()) <= 24:
            t2 = (int(self.val()), 0)
            self.take()
        else:
            self.i = save
            return False
        # '18h 30' split by the tokenizer means 18h30
        if (self.kind() == 'num' and t2[1] == 0 and self.val() in {'00', '15', '30', '45'}
                and not self.at_month(1)):
            t2 = (t2[0], int(self.val()))
            self.take()
        self.rule['windows'].append({'days': [], 'start': fmt_time(t1), 'end': fmt_time(t2),
                                     '_join': self._joined()})
        if adjacent:
            self.rule['flags'].append('adjacent times read as a range')
        return True

    def match_duration(self):
        # a minute figure that is not the panel's max stay belongs to a condition
        if (self.kind() == 'min' and self.rule['prohibition'] != 'timeLimit'
                and (self.rule['exceptions'] or self.rule['conditions'])):
            self.rule['conditions'].append(self.val())
            self.take()
            return True
        # NUM [H|HEURES] or NUM MIN or TIME immediately after the prefix
        if self.kind() == 'min':
            n = int(re.match(r'\d+', self.val()).group())
            self.rule['maxStayMinutes'] = n
            self.take()
            return True
        if self.kind() == 'num':
            n = int(self.val())
            nxt = self.up(1)
            if nxt in {'H', 'HEURES', 'HEURE', 'MIN'} or self.kind(1) == 'min':
                if n <= 48:
                    self.rule['maxStayMinutes'] = n * 60 if nxt != 'MIN' else n
                    self.take()
                    if self.up() in {'H', 'HEURES', 'HEURE', 'MIN'}:
                        self.take()
                    return True
            return False
        if (self.kind() == 'time' and self.rule['maxStayMinutes'] is None
                and not self.rule['windows']):
            t = parse_time(self.val())
            if t[0] > 24:  # 48H is a duration, not an hour of the day
                self.rule['maxStayMinutes'] = t[0] * 60 + t[1]
                self.take()
                return True
            nxt = self.kind(1)
            if nxt is None:
                self.rule['maxStayMinutes'] = t[0] * 60 + t[1]
                self.take()
                return True
            if nxt == 'time':
                t = parse_time(self.val())
                self.rule['maxStayMinutes'] = t[0] * 60 + t[1]
                self.take()
                return True
            if (self.is_range_sep(1) and self.kind(2) == 'time'
                    and ((self.kind(3) == 'punct' and self.val(3) == '@')
                         or (self.kind(3) == 'word' and self.up(3) in {'A', 'À', 'AU'}))
                    and self.kind(4) == 'time'):
                t = parse_time(self.val())
                self.rule['maxStayMinutes'] = t[0] * 60 + t[1]
                self.take()
                return True
        return False

    def match_time(self):
        if self.kind() != 'time':
            return False
        t = parse_time(self.val())
        self.rule['windows'].append({'days': [], 'start': fmt_time(t), 'end': None,
                                     '_join': self._joined()})
        self.take()
        return True

    def match_days(self):
        if not self.at_day():
            return False
        seq = []          # list of (day, seps_before)
        seps = []
        while True:
            if self.at_day():
                seq.append((DAYS[fold(self.up())], seps))
                seps = []
                self.take()
                continue
            # gather separators, then decide if a day follows
            j = 0
            cand = []
            while True:
                if self.kind(j) == 'punct' and self.val(j) in {'-', ',', '.', '@'}:
                    cand.append(self.val(j)); j += 1
                elif self.kind(j) == 'word' and self.up(j) in {'ET', 'OU', 'A', 'À', 'AU'}:
                    cand.append(self.up(j)); j += 1
                else:
                    break
            if cand and self.at_day(j):
                seps = cand
                self.take(j)
                continue
            break
        days = []
        for idx, (d, sp) in enumerate(seq):
            if idx > 0 and any(s in {'A', 'À', 'AU'} for s in sp):
                days.extend(expand_day_range(days[-1] if days else seq[idx - 1][0], d)[1:])
            else:
                days.append(d)
        # dedupe, keep order
        seen = set()
        days = [d for d in days if not (d in seen or seen.add(d))]
        wins = self.rule['windows']
        idx = next((j for j in range(len(wins) - 1, -1, -1) if not wins[j]['days']), None)
        if idx is not None:
            wins[idx]['days'] = days
            # a single day set after '8h-12h ET 14h-18h' governs both windows
            while idx > 0 and not wins[idx - 1]['days']:
                idx -= 1
                wins[idx]['days'] = days
            return True
        wins.append({'days': days, 'start': None, 'end': None})
        return True

    def _match_phrase_list(self, phrases):
        best = None
        for phrase, payload in phrases:
            ptoks = tokenize(normalize(phrase))
            n = len(ptoks)
            chunk = self.toks[self.i:self.i + n]
            if [(k, fold(v)) for k, v in chunk] == [(k, fold(v)) for k, v in ptoks]:
                if best is None or n > best[0]:
                    best = (n, payload)
        if best:
            self.take(best[0])
            return best[1]
        return None

    def match_exception(self):
        if self.up() not in {'EXCEPTE', 'EXCEPTÉ', 'EXEPTE', 'ECXEPTE', 'EXECPTE',
                             'SAUF', '1EXCEPTE', '1EXCEPTÉ'}:
            return False
        self.take()
        exc = {'kind': None, 'kinds': [], 'raw': [], 'days': [], 'start': None,
               'end': None, 'dateRange': None, 'modifiers': []}
        while self.up() in {'AUX', 'AU', 'DU', 'DE', 'A', 'À', 'DES'} and not self.at_day(1):
            self.take()
        # consume any mixture of window/day/date/credential/modifier
        guard = 0
        while guard < 30:
            guard += 1
            if self.match_time_range_exc(exc):
                continue
            if self.at_day():
                save = self.i
                before = len(self.rule['windows'])
                self.match_days()
                w = self.rule['windows'].pop() if len(self.rule['windows']) > before else None
                if w:
                    exc['days'] += w['days']
                else:
                    self.i = save
                continue
            save = self.i
            if self.match_date():
                exc['dateRange'] = self.rule['dateRanges'].pop()
                continue
            self.i = save
            payload = self._match_phrase_list(EXCEPTION_PHRASES)
            if payload:
                exc['kinds'].append(payload)
                exc['kind'] = exc['kind'] or payload
                continue
            # modifiers
            got = self.match_exception_modifier(exc)
            if got:
                continue
            break
        if exc['kind'] is None and (exc['start'] or exc['days'] or exc['dateRange']):
            exc['kind'] = 'window'
        self.rule['exceptions'].append(exc)
        return True

    def match_time_range_exc(self, exc):
        if self.kind() != 'time':
            return False
        save = self.i
        t1 = parse_time(self.val())
        self.take()
        if self.is_range_sep():
            self.take()
            if self.kind() == 'time':
                t2 = parse_time(self.val())
                self.take()
                exc['start'], exc['end'] = fmt_time(t1), fmt_time(t2)
                return True
        self.i = save
        return False

    def match_exception_modifier(self, exc):
        # (PICTO), (2 SECTEURS), (300 x 450), (silhouette), (Bleu), 2h, 15 min, SECTEUR XX, #
        save = self.i
        if self.kind() == 'punct' and self.val() == '(':
            # consume a balanced parenthetical if it only holds modifiers
            depth = 0
            j = self.i
            while j < len(self.toks):
                if self.toks[j] == ('punct', '('):
                    depth += 1
                elif self.toks[j] == ('punct', ')'):
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            inner = ' '.join(v for _, v in self.toks[self.i:j + 1])
            if re.search(r'SECTEUR|PICTO|SILHOUETTE|BLEU|MUNICIPAL|300|450|400|600|', inner, re.I) or True:
                exc['modifiers'].append(inner)
                self.take(j + 1 - self.i)
                return True
        if self.kind() == 'min':
            exc['modifiers'].append(self.val())
            self.take()
            return True
        if self.kind() == 'num' and self.up(1) in {'SECTEURS', 'SECTEUR', 'MIN', 'H', 'HEURES'}:
            exc['modifiers'].append(self.val() + ' ' + self.up(1))
            self.take(2)
            return True
        if (self.kind() == 'time' and self.rule['maxStayMinutes'] is None
                and not self.is_range_sep(1)):
            # e.g. EXCEPTE AUTOBUS TOURISTIQUE 2h
            exc['modifiers'].append(self.val())
            self.take()
            return True
        if self.up() in {'SECTEUR'}:
            exc['modifiers'].append(self.up())
            self.take()
            if self.up() == 'XX' or self.kind() == 'num':
                exc['modifiers'].append(self.up())
                self.take()
            return True
        if self.kind() == 'punct' and self.val() == '#':
            exc['modifiers'].append('#')
            self.take()
            if self.kind() == 'num':
                exc['modifiers'].append(self.val())
                self.take()
            return True
        return False

    def match_condition(self):
        payload = self._match_phrase_list([(p, p) for p in CONDITION_PHRASES])
        if payload:
            self.rule['conditions'].append(payload)
            if fold(payload) in {'RESERVE', 'RÉSERVÉ'}:
                # reserved parking: the following payload names who may park
                guard = 0
                while guard < 10:
                    guard += 1
                    if self.at_day():
                        self.match_days()
                        continue
                    if self.match_time_range():
                        continue
                    got = self._match_phrase_list(EXCEPTION_PHRASES)
                    if got:
                        self.rule['exceptions'].append(
                            {'kind': got, 'kinds': [got], 'raw': [], 'days': [],
                             'start': None, 'end': None, 'dateRange': None,
                             'modifiers': [], 'note': 'reserved'})
                        continue
                    if self.match_exception_modifier({'modifiers': []}):
                        continue
                    break
            return True
        # a credential phrase standing alone still expresses a condition
        got = self._match_phrase_list(EXCEPTION_PHRASES)
        if got:
            exc = {'kind': got, 'kinds': [got], 'raw': [], 'days': [], 'start': None,
                   'end': None, 'dateRange': None, 'modifiers': [], 'note': 'bare'}
            self.rule['exceptions'].append(exc)
            guard = 0
            while guard < 10:
                guard += 1
                if self.match_exception_modifier(exc):
                    continue
                break
            return True
        return False

    def match_length(self):
        # 3 M / 50 MÈTRES / 5m
        if self.kind() == 'num' and self.up(1) in {'M', 'MÈTRES', 'METRES'}:
            self.rule['conditions'].append(f'{self.val()} m')
            self.take(2)
            return True
        return False

    def match_dimension(self):
        # 400 X 600 inside a parenthetical
        if self.kind() == 'num' and self.up(1) in {'X', 'x'} and self.kind(2) == 'num':
            self.rule['conditions'].append(f'{self.val()}x{self.val(2)}')
            self.take(3)
            return True
        return False

    def match_filler(self):
        if self.kind() == 'word' and self.up() in FILLER_WORDS:
            self.take()
            return True
        if self.kind() == 'punct' and self.val() in FILLER_PUNCT:
            self.take()
            return True
        return False

    def run(self):
        if not self.match_prefix():
            self.notes.append('no prohibition prefix')
        guard = 0
        while self.i < len(self.toks) and guard < 500:
            guard += 1
            if (self.match_exception() or self.match_interval() or
                    self.match_date() or self.match_time_range() or
                    self.match_duration() or self.match_time() or
                    self.match_days() or self.match_condition() or
                    self.match_length() or self.match_dimension() or
                    self.match_filler()):
                continue
            self.residual.append(self.val())
            self.take()
        return self

    def result(self):
        for w in self.rule['windows']:
            w.pop('_join', None)
            if w['start'] == '24:00':
                w['start'] = '00:00'
        return {
            'text': self.text,
            'prohibition': self.rule['prohibition'],
            'maxStayMinutes': self.rule['maxStayMinutes'],
            'windows': self.rule['windows'],
            'dateRanges': self.rule['dateRanges'],
            'exceptions': self.rule['exceptions'],
            'conditions': self.rule['conditions'],
            'flags': self.rule['flags'],
            'residual': self.residual,
            'notes': self.notes,
        }


def main():
    rows = list(csv.DictReader(open(CSV_PATH, encoding='utf-8-sig')))
    reel = [r for r in rows if r['DESCRIPTION_REP'] == 'Réel']
    by_text = collections.defaultdict(lambda: {'count': 0, 'codes': set()})
    for r in reel:
        t = r['DESCRIPTION_RPA']
        by_text[t]['count'] += 1
        by_text[t]['codes'].add(r['CODE_RPA'])

    out = []
    for text, meta in sorted(by_text.items(), key=lambda kv: -kv[1]['count']):
        p = Parser(text).run()
        res = p.result()
        res['count'] = meta['count']
        res['codes'] = sorted(meta['codes'])
        res['status'] = 'parsed' if not res['residual'] else 'unparsed'
        out.append(res)

    with open(HERE / 'panel-corpus.jsonl', 'w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    parsed = [r for r in out if r['status'] == 'parsed']
    print(f'texts: {len(out)}  parsed: {len(parsed)}  unparsed: {len(out)-len(parsed)}')
    print(f'panels parsed: {sum(r["count"] for r in parsed)} / {sum(r["count"] for r in out)}')
    print()
    res = collections.Counter()
    for r in out:
        if r['residual']:
            res[' '.join(r['residual'])] += 1
    print('top residuals:')
    for k, v in res.most_common(40):
        print(f'{v:4d}  {k}')


if __name__ == '__main__':
    main()
