#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generator PROCEDURA_IDCC_TSO_v8.html — pełna instrukcja procesu IDCC dla dyspozytora PSE.

Założenia v8 (budowa od nowa):
  • JEDEN uniwersalny pulpit FIDx dla iteracji IDCC(b)–(e); iteracja = podstawienie prefiksu
    (FID2 / FID3C / FID3). IDCC(a) opisany osobno — ma własny, krótki pulpit.
  • Opisane WSZYSTKIE czynności procesu: automatyczne (A), dyspozytorskie (D) i fallbackowe (F).
  • Ekrany z CCM (screens/ccm) wpięte przy czynnościach ręcznych.

Źródła:
  popup_content_IDCC.json      — katalog 78 pozycji pulpitu (obszar, kod, TET/CET, profil, opis, ścieżka)
  CCM/staticHints-IDCC-all.txt — stany kafelków (sytuacja + procedury awaryjne) per kod
  Inwentarz_IDCC.md            — narzędzia N01–N22, profile stanów, ryzyka U01–U23, procedury P01–P06, buckety
  Ryzyka_pelna_baza_IDCC.md    — pełne karty ryzyk R01–R29
  screens_manifest.json        — 309 ekranów (opis, jakość, podpis)
  process2_*.html / frag7_*.html — BPD (PSE-focused), harmonogram HLBP, maski, walidacja NOR/BUP, maile
"""
import functools, hashlib, json, re, html, sys
from pathlib import Path
from collections import Counter, OrderedDict, defaultdict

import docx
import markdown

ROOT = Path(__file__).parent
OUT = ROOT / 'PROCEDURA_IDCC_TSO_v8.html'
DOCTYTUL = 'Procedura operacyjna procesu IDCC dla dyspozytora PSE (TSO)'
DOCVER = 'v8.0'
DOCDATE = '31.07.2026'


def esc(s):
    return html.escape(str(s if s is not None else ''))


def on_plain_text(h, fn):
    """Zastosuj fn tylko do tekstu poza znacznikami i poza istniejącymi hiperłączami.

    Chroni przed zagnieżdżonym <a> (przeglądarka zamyka wtedy link wcześniej i reszta
    podpisu przestaje być klikalna) oraz przed podmianą wewnątrz atrybutów.
    """
    parts = re.split(r'(<a\b[^>]*>.*?</a>|<[^>]+>)', h, flags=re.S)
    return ''.join(p if p.startswith('<') else fn(p) for p in parts)


# ── styl inżynierski: bez długich myślników ───────────────────────────────
_CYTAT = re.compile(r'„[^„”"]*[”"]|"[^"]*"')


def _ksztalt(w):
    """Wzorzec kodu (cyfry → '#'); None, gdy słowo nie zawiera cyfry, więc nie jest kodem."""
    return re.sub(r'\d+', '#', w) if any(c.isdigit() for c in w) else None


def _endash_text(t):
    """Półpauza w roli myślnika zdaniowego → pauza (normalizowana regułami niżej).

    Bez zmian zostają:
      • zakresy bez spacji: 'U01–U23', 'IDCC(b)–(e)', '50Hertz–PSE',
      • zakresy kod – kod:  'ID2_1 – ID2_25',
      • wartości wpisywane albo wybierane w narzędziu: „Process failed – v1",
        „310 – Individual CB Validation" (zmiana zepsułaby polecenie dla dyspozytora).
    """
    if '–' not in t:
        return t

    def konwertuj(frag):
        def zamien(m):
            # spacje wokół myślnika zostają poza dopasowaniem (są w lookaround), stąd strip
            a = re.search(r'\S+$', frag[:m.start()].rstrip())
            b = re.match(r'\S+', frag[m.end():].lstrip())
            if a and b:
                k = _ksztalt(a.group())
                if k is not None and k == _ksztalt(b.group()):
                    return m.group()                    # zakres kod – kod
            return '—'
        # tylko półpauza oddzielona spacjami (albo otwierająca węzeł); zakresy bez spacji zostają
        return re.sub(r'(?:(?<=\s)|^)–(?=\s|$)', zamien, frag)

    out, i = [], 0
    for m in _CYTAT.finditer(t):
        out.append(konwertuj(t[i:m.start()]))
        out.append(m.group())                           # treść w cudzysłowie bez zmian
        i = m.end()
    out.append(konwertuj(t[i:]))
    return ''.join(out)


def _nodash_text(t, after_close=False):
    """Zamiana długiego myślnika w pojedynczym węźle tekstowym.

    Reguły (kolejność ma znaczenie):
      '—' jako jedyna treść komórki       → 'brak'
      'etykieta — opis' (krótka etykieta) → 'etykieta: opis'
      pozostałe wtrącenia w zdaniu        → przecinek
    """
    t = _endash_text(t)
    if '—' not in t:
        return t
    if set(t.strip()) <= set('— /|,;.'):  # myślnik jako jedyna treść pola = brak wartości
        return t.replace('—', 'brak')
    if '\n' in t:  # każdą linię (np. pozycję listy) traktuj osobno
        return '\n'.join(_nodash_text(line, after_close and i == 0)
                         for i, line in enumerate(t.split('\n')))
    # myślnik otwierający węzeł: po znaczniku zamykającym jest kontynuacją zdania
    t = re.sub(r'^\s*—\s*', ', ' if after_close else '', t)
    parts = t.split('—')
    out = parts[0]
    for i, seg in enumerate(parts[1:]):
        head = out[max(0, out.rfind('.') + 1):].strip()
        sep = ': ' if i == 0 and len(head) <= 45 and ':' not in head else ', '
        out = out.rstrip() + sep + seg.lstrip()
    return out


def nodash(h):
    """Usuwa długie myślniki z treści dokumentu (tekst, title=, alt=), pomijając znaczniki."""
    # lookahead na '<', żeby znacznik kolejnego węzła nie został skonsumowany przez poprzednie dopasowanie
    h = re.sub(r'(<[^>]+>)([^<]+)(?=<)',
               lambda m: m.group(1) + _nodash_text(m.group(2), m.group(1).startswith('</')), h)
    h = re.sub(r'((?:title|alt)=")([^"]*)"', lambda m: m.group(1) + _nodash_text(m.group(2)) + '"', h)
    return h


# ══════════════════════════════════════════════════════════════════════════
# 1. ŹRÓDŁA
# ══════════════════════════════════════════════════════════════════════════
FILES = json.load(open(ROOT / 'popup_content_IDCC.json', encoding='utf-8'))
MAN = json.load(open(ROOT / 'screens_manifest.json', encoding='utf-8'))
BYFILE = {m['file']: m for m in MAN}

try:
    from PIL import Image
    for _m in MAN:
        try:
            with Image.open(ROOT / _m['file']) as _im:
                _m['_wh'] = _im.size
        except Exception:
            _m['_wh'] = (0, 0)
except ImportError:
    for _m in MAN:
        _m['_wh'] = (9999, 9999)

md = markdown.Markdown(extensions=['tables', 'attr_list', 'md_in_html', 'sane_lists'])


def md2html(text):
    md.reset()
    # python-markdown nie zna ~~przekreślenia~~ — konwersja ręczna
    return re.sub(r'~~(.+?)~~', r'<del>\1</del>', md.convert(text))


def inw_slice(start, end, prefix=''):
    inw = (ROOT / 'Inwentarz_IDCC.md').read_text(encoding='utf-8')
    return md2html(prefix + inw.split(start)[1].split(end)[0])


def load_frag(name):
    """Wczytaj gotowy fragment HTML (bez <html>/<body>)."""
    p = ROOT / name
    if not p.exists():
        return ''
    t = p.read_text(encoding='utf-8')
    t = re.sub(r'(?is)</?(html|head|body)[^>]*>', '', t)
    return t.strip()


# ── ekrany ────────────────────────────────────────────────────────────────
def is_micro(m):
    w, h = m.get('_wh', (9999, 9999))
    return w < 140 and h < 140


def is_good(m):
    if m.get('quality') in ('duplicate', 'blurred'):
        return False
    if re.search(r'nieczyteln|duplikat', m.get('caption', ''), re.I):
        return False
    return True


USED_SHOTS = set()


def shot(file, cap=None, cls='shot'):
    """Pojedynczy ekran jako figura."""
    if file not in BYFILE:
        return ''
    m = BYFILE[file]
    USED_SHOTS.add(file)
    cap = cap or m.get('caption') or m.get('shows') or ''
    # width/height rezerwują miejsce przed wczytaniem obrazu. Bez nich 1200 leniwych
    # ekranów przesuwa treść w trakcie czytania, a skok do kotwicy ląduje obok celu,
    # bo obrazy nad nią dopiero po skoku dostają swoją wysokość.
    wh = m.get('_wh') or (0, 0)
    rozm = f' width="{wh[0]}" height="{wh[1]}"' if 0 < wh[0] < 9999 else ''
    return (f'<figure class="{cls}"><img loading="lazy" src="{esc(file)}"{rozm} alt="{esc(cap)}">'
            f'<figcaption>{esc(cap)}</figcaption></figure>')


def shots(files, cap_over=None):
    """Siatka ekranów; cap_over = dict plik→podpis nadpisujący."""
    cap_over = cap_over or {}
    figs = ''.join(shot(f, cap_over.get(f)) for f in files if f in BYFILE)
    return f'<div class="grid">{figs}</div>' if figs else ''


def gallery(title, prefix, note='', limit=None):
    """Zwijana galeria wszystkich dobrych ekranów z danego katalogu manifestu."""
    # galeria pokazuje komplet materiału ze źródła; ekran użyty wcześniej przy czynności
    # albo w karcie ryzyka pojawia się tu ponownie, bo powtórzenia są dopuszczone
    files = [m['file'] for m in MAN
             if m['file'].startswith(prefix) and is_good(m) and not is_micro(m)]
    if limit:
        files = files[:limit]
    if not files:
        return ''
    n = f'<p class="note">{note}</p>' if note else ''
    return (f'<details class="gal"><summary>{esc(title)} — {len(files)} {ekrany(len(files))} '
            f'(rozwiń)</summary>{n}{shots(files)}</details>')


def ekrany(n):
    """Polska odmiana: 1 ekran, 2–4 ekrany, 5+ ekranów (z wyjątkiem 12–14)."""
    if n == 1:
        return 'ekran'
    return 'ekrany' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'ekranów'


def iconstrip(files):
    """Pasek wycinków interfejsu w rozmiarze rzeczywistym.

    Komórka paska ma stałą szerokość, więc trafia tu wyłącznie wycinek mikro; szerszy
    wycinek (np. cały nagłówek tabeli pulpitu) zostałby ściśnięty do nieczytelnego paska,
    dlatego idzie do zwykłej siatki ekranów pod paskiem.
    """
    cells, duze = [], []
    for f in files:
        if f not in BYFILE:
            continue
        m = BYFILE[f]
        if not is_micro(m):
            duze.append(f)
            continue
        USED_SHOTS.add(f)
        cap = m.get('caption') or m.get('shows') or ''
        wh = m.get('_wh') or (0, 0)
        rozm = f' width="{wh[0]}" height="{wh[1]}"' if 0 < wh[0] < 9999 else ''
        cells.append(f'<span class="icell" title="{esc(cap)}"><img src="{esc(f)}"{rozm} alt="{esc(cap)}">'
                     f'<small>{esc(cap[:64])}</small></span>')
    pasek = f'<div class="iconstrip">{"".join(cells)}</div>' if cells else ''
    return pasek + shots(duze)


# ── stany kafelków (staticHints) ──────────────────────────────────────────
def parse_hints():
    t = (ROOT / 'CCM' / 'staticHints-IDCC-all.txt').read_text(encoding='utf-8')
    blocks = re.split(r"\n    '([^']+)':\s*\[", t)
    res = OrderedDict()
    for i in range(1, len(blocks), 2):
        key, body = blocks[i], blocks[i + 1]
        name, code = key.split('^')
        states = []
        for statuses_raw, rest in re.findall(r'\{\s*status:\s*\[(.*?)\](.*?)\}', body, re.S):
            cols = re.findall(
                r"colName:\s*'((?:[^'\\]|\\.)*)',\s*status:\s*DashboardItemStatus\.([A-Z_]+)",
                statuses_raw)

            def field(n):
                m = re.search(n + r":\s*'((?:[^'\\]|\\.)*)'", rest, re.S)
                return m.group(1).replace("\\'", "'").replace('\\"', '"') if m else ''

            states.append({
                'cols': [(c.replace("\\'", "'"), s) for c, s in cols],
                'sit': field('situationDescription'),
                'proc': field('emergencyProcedures'),
                'desc': field('fileDesc'),
                'path': field('filePath'),
            })
        res[code] = {'name': name, 'states': states}
    return res


HINTS = parse_hints()


def univ(code):
    """Kod iteracyjny → kod uniwersalny (FID2-710 → FIDx-710)."""
    c = re.sub(r'^FID(3C|3|2|1)-', 'FIDx-', code)
    c = re.sub(r'^XID(3C|3)?_RA$', 'XIDx_RA', c)
    c = re.sub(r'^PERUN_ID(3C|3|2)', 'PERUN_IDx', c)
    c = re.sub(r'^RAP_PERUN_ID(3C|3|2)', 'RAP_PERUN_IDx', c)
    return c


IMPERATIV = [
    (r'[Nn]ależy zweryfikować', 'zweryfikuj'), (r'[Nn]ależy zgłosić', 'zgłoś'),
    (r'[Nn]ależy sprawdzić', 'sprawdź'), (r'[Nn]ależy odczytać', 'odczytaj'),
    (r'\bZweryfikować\b', 'Zweryfikuj'), (r'\bSprawdzić\b', 'Sprawdź'),
    (r'\bOdczytać\b', 'Odczytaj'), (r'\bsytuację zgłosić', 'zgłoś sytuację'),
    (r'ewentualnie zgłosić problem', 'w razie potrzeby zgłoś problem'),
    (r'ew\. zgłosić problem', 'w razie potrzeby zgłoś problem'),
    (r'→\s*zweryfikować', '→ zweryfikuj'),
    (r'Jeśli TAK to należy go niezwłocznie pozyskać ręcznie i wysłać ją',
     'Jeśli tak, pozyskaj plik ręcznie i wyślij go'),
]


def univ_text(s):
    # usterka w źródle staticHints: brak separatora przed „szczegóły w bazie ryzyk"
    s = re.sub(r'(Core CC Tool|CCCt|Perun4V|MinIO)\s+szczegóły', r'\1. Szczegóły', s)
    for pat, rep in IMPERATIV:  # jednolity tryb rozkazujący w całym dokumencie
        s = re.sub(pat, rep, s)
    s = re.sub(r'FID(3C|3|2|1)-', 'FIDx-', s)
    s = re.sub(r'\bID(3C|3|2)\b', 'IDx', s)
    s = re.sub(r'PERUN_ID(3C|3|2)', 'PERUN_IDx', s)
    s = re.sub(r'XID(3C|3)?_RA', 'XIDx_RA', s)
    return s


# uniwersalny słownik stanów: kod uniwersalny → pierwszy napotkany zestaw stanów
UHINTS = OrderedDict()
for code, d in HINTS.items():
    u = univ(code)
    if u not in UHINTS:
        UHINTS[u] = {'name': univ_text(d['name']), 'states': d['states'], 'src': code}

# katalog pozycji pulpitu: kod uniwersalny → {iteracja: (TET, CET, wersja)}
TIMES = defaultdict(dict)
META = {}
for r in FILES:
    u = univ(r['kod'])
    if r['nazwa_przeplywu'].startswith('IVA Backup'):
        u = 'FIDx-710_BACKUP'
    # nazwa przepływu w źródle zawiera numer iteracji („Raporty ID3C z Perun"); klucz musi być
    # uniwersalny, inaczej każda iteracja tworzy osobny wpis i godziny (c)/(d) gubią się
    key = (u, univ_text(r['nazwa_przeplywu']))
    TIMES[key][r['iteracja']] = (r['target_end_time'], r['critical_end_time'], r['wersja'])
    META.setdefault(key, {
        'profil': r['profil'],
        'opis': univ_text(r['opis_pliku']),
        'sciezka': univ_text(r['sciezka_pliku']),
        'zrodlo': r['zrodlo'],
    })


def times_row(ucode, flow=None):
    """Wiersz TET/CET dla wszystkich iteracji dla danego kodu uniwersalnego.

    Nazwy przepływów w źródle bywają niespójne między iteracjami („Final Intraday NTC"
    vs „Final Intraday NTCs"), dlatego wpisy o tym samym kodzie scalamy, a trafienie
    po nazwie ma pierwszeństwo tam, gdzie występuje."""
    exact, merged = {}, {}
    for (u, f), v in TIMES.items():
        if u != ucode:
            continue
        merged.update(v)
        if flow is not None and f == flow:
            exact.update(v)
    return {**merged, **exact}


def meta_row(ucode, flow=None):
    """Metadane pozycji (profil, opis, ścieżka, źródło) z tą samą tolerancją nazw co times_row()."""
    fallback = {}
    for (u, f), v in META.items():
        if u != ucode:
            continue
        if flow is not None and f == flow:
            return v
        fallback = fallback or v
    return fallback


# ── kafelki graficzne ─────────────────────────────────────────────────────
STATUS_PL = {
    'SUCCESS': ('Sukces — dokument obsłużony poprawnie', 'ok'),
    'FORCEDSUCCESS': ('Status ręczny „R" nadany przez dyspozytora', 'ok'),
    'SENTMANUALLY': ('Wysłany ręcznie z CCM przed CET („W")', 'ok'),
    'SENTMANUALLYAFTERCET': ('Wysłany ręcznie z CCM po CET („W po CET")', 'warn'),
    'CONN_AFTER_CET': ('Dostarczony / zwalidowany po CET', 'warn'),
    'WARNING': ('Zbliża się Target End Time — brak dokumentu', 'warn'),
    'FAILURE': ('Błąd / brak dokumentu przed CET', 'err'),
    'ACKNOTRECEIVED': ('Brak potwierdzenia ACK (proces niezakończony)', 'err'),
    'FILESIZEBAD': ('Niepoprawny rozmiar pliku', 'err'),
    'EXCEEDED': ('Przekroczono Critical End Time', 'err'),
    'PROCESSRUNNING': ('Przetwarzanie w toku', 'run'),
    'UNKNOWN': ('Brak dokumentu / stan nieokreślony', 'idle'),
}
ENUM2TILE = {
    'SUCCESS': 'zielony.png', 'FORCEDSUCCESS': 'zielony_R.png', 'SENTMANUALLY': 'ciemnozielony_W.png',
    'SENTMANUALLYAFTERCET': 'W_po_CET.png', 'CONN_AFTER_CET': 'fioletowy.png', 'WARNING': 'pomarańczowy.png',
    'FAILURE': 'czerwony.png', 'ACKNOTRECEIVED': 'czerwony_q.png', 'FILESIZEBAD': 'czerwony_excl.png',
    'EXCEEDED': 'czarny.png', 'PROCESSRUNNING': 'szary_q.png', 'UNKNOWN': 'szary.png',
}


# ── kategorie działania A–D (triage) ──────────────────────────────────────
# Źródło: Drzewka_ryzyk_IDCC.html — drzewka decyzyjne per plik, w których każdy stan jest
# przypisany do kategorii. Dopasowanie idzie po zestawie kafelków, nie po tekście sytuacji:
# opisy były redagowane po wygenerowaniu drzewek, kombinacja kafelków jest niezmienna.
KAT_TILE = {'zielony': 'SUCCESS', 'zielony R': 'FORCEDSUCCESS', 'ciemnozielony W': 'SENTMANUALLY',
            'W po CET': 'SENTMANUALLYAFTERCET', 'fioletowy': 'CONN_AFTER_CET',
            'pomarańczowy': 'WARNING', 'czerwony': 'FAILURE', 'czerwony ?': 'ACKNOTRECEIVED',
            'czerwony !': 'FILESIZEBAD', 'czarny': 'EXCEEDED', 'szary ?': 'PROCESSRUNNING',
            'szary': 'UNKNOWN', 'puste': 'PUSTE'}
KAT_OPIS = {
    'A': ('OK', 'Stan poprawny. Bez działań, wyłącznie odnotowanie.'),
    'B': ('MONITORING', 'Stan przejściowy. Obserwuj pozycję i sprawdź ponownie przed bramką.'),
    'C': ('BACKUP WYMAGANY', 'Uruchom procedurę backupową z kolumny obok.'),
    'D': ('KRYTYCZNY', 'Bramka CET przekroczona lub proces zerwany. Zgłoś i eskaluj.'),
}


def parse_kategorie():
    t = (ROOT / 'Drzewka_ryzyk_IDCC.html').read_text(encoding='utf-8')
    res = {}
    for blok in re.findall(r'<details class="file".*?</details>', t, re.S):
        kod = re.search(r'<summary>([A-Za-z0-9_\-]+)\s*—', blok).group(1)
        parts = re.split(r'<span class="ncat">Kategoria ([A-D]) —', blok)
        for i in range(1, len(parts), 2):
            kat, body = parts[i], parts[i + 1]
            for st in re.findall(r'<span class="nstate">(.*?)</span>\s*<ul>', body, re.S):
                tiles = tuple(KAT_TILE.get(x, x)
                              for x in re.findall(r'class="tt"[^>]*title="([^"]*)"', st))
                res.setdefault(univ(kod), {}).setdefault(tiles, kat)
    return res


UKAT = parse_kategorie()
KAT_MISS = []


def kategoria(code, cols):
    """Kategoria działania dla stanu. Klucz: kod uniwersalny + zestaw statusów kafelków.

    Drzewka rysują pusty kafelek („puste") tam, gdzie staticHints ma UNKNOWN, stąd
    dopasowanie zapasowe po podmianie."""
    key = tuple(en for _, en in cols)
    d = UKAT.get(code, {})
    k = d.get(key) or d.get(tuple('PUSTE' if e == 'UNKNOWN' else e for e in key))
    if not k:
        KAT_MISS.append((code, key))
    return k or '?'


def kat_badge(k):
    nazwa, opis = KAT_OPIS.get(k, ('?', 'Brak przypisania kategorii.'))
    return f'<span class="kat kat{k}" title="{esc(opis)}"><b>{k}</b> {esc(nazwa)}</span>'


@functools.lru_cache(maxsize=None)
def wymiary_pliku(sciezka):
    """Rozmiar obrazu spoza manifestu (kafelki) albo pusty napis."""
    try:
        with Image.open(ROOT / sciezka) as im:
            return f' width="{im.size[0]}" height="{im.size[1]}"'
    except Exception:
        return ''


def tile(colname, enum):
    lab, _ = STATUS_PL.get(enum, (enum, 'idle'))
    plik = f'img_ccm/tiles/{ENUM2TILE.get(enum, "puste.png")}'
    return (f'<span class="tcell" title="{esc(colname)}: {esc(lab)} ({esc(enum)})">'
            f'<img class="tile" src="{plik}"{wymiary_pliku(plik)} alt="{esc(lab)}">'
            f'<span class="tlab">{esc(colname)}</span></span>')


def tile_only(enum, title=''):
    lab, _ = STATUS_PL.get(enum, (enum, 'idle'))
    plik = f'img_ccm/tiles/{ENUM2TILE.get(enum, "puste.png")}'
    return (f'<img class="tile"{wymiary_pliku(plik)} title="{esc(title or lab)}" '
            f'alt="{esc(lab)}" src="{plik}">')


# ══════════════════════════════════════════════════════════════════════════
# 2. UNIWERSALNY PULPIT FIDx  (odwzorowanie ekranu „IDCC(x)")
# ══════════════════════════════════════════════════════════════════════════
CCT, CCV, MIN, SFTP = 'cct', 'ccv', 'min', 'sftp'
COLS = [(CCT, 'CCtool wysł.'), (CCV, 'CCtool zwalid.'), (MIN, 'MinIO'), (SFTP, 'sFTP/ZP wysł.')]

# (poziom, nazwa przepływu, kod, kolumny aktywne)
#   poziom 0 = pozycja samodzielna, 'G' = nagłówek agregatu (rozwijany), 1 = składowa agregatu
PULPIT = [
    ('IDCC(x) — Dane wejściowe Initial TSO receiving', [
        (0, 'GLSK', 'FIDx-607', [CCT, CCV]),
        (0, 'CBCORA', 'FIDx-617', [CCT, CCV]),
    ]),
    ('IDCC(x) — Individual Validation', [
        ('G', 'Paczka ZIP IDx do Perun', 'PERUN_IDx', [MIN, SFTP]),
        (1, 'Merged Generation and Load Shift Keys (GLSK)', 'FIDx-610', [MIN]),
        (1, 'Merged DACF/IDCF Common Grid Model (CGM)', 'FIDx-620', [MIN]),
        (1, 'Reference Program (RefProg)', 'FIDx-632', [MIN]),
        (1, 'Initial FB Domain (RefProg Bal)', 'FIDx-645', [MIN]),
        (1, 'Real Generation and Load Shift Keys (GLSK)', 'FIDx-657', [MIN]),
        (1, 'CGM Data Quality Check', 'FIDx-659', [MIN]),
        (1, 'Individual Filtered Critical Branches (CB)', 'FIDx-665', [MIN]),
        (1, 'Vertices of Initial FB Domain', 'FIDx-701', [MIN]),
        (1, 'Plik ze środkami zaradczymi z aplikacji KreatorDACF_CGMES', 'XIDx_RA', [MIN]),
        (0, 'IVA', 'FIDx-710', [CCT, CCV, MIN]),
        ('G', 'IVA Backup', 'FIDx-710', [MIN]),
        (1, 'Reference Program (RefProg)', 'FIDx-632', [MIN]),
        (1, 'Initial FB Domain (RefProg Bal)', 'FIDx-645', [MIN]),
        (1, 'Initial Intraday ATCs', 'FIDx-882', [MIN]),
        (0, 'Raporty IDx z Perun', 'RAP_PERUN_IDx', [SFTP]),
    ]),
    ('IDCC(x) — Walidacja domeny ATC', [
        ('G', 'Vertices of Initial FB Domain / CB Validation file ATC', 'FIDx-701_ATC', [MIN]),
        (1, 'Reference Program (RefProg)', 'FIDx-632', [MIN]),
        (1, 'Initial FB Domain (RefProg Bal)', 'FIDx-645', [MIN]),
        (1, 'Initial Intraday ATCs', 'FIDx-882', [MIN]),
        ('G', 'Paczka ZIP IDx_ATC do Perun', 'PERUN_IDx_ATC', [MIN, SFTP]),
        (1, 'Merged Generation and Load Shift Keys (GLSK)', 'FIDx-610', [MIN]),
        (1, 'Merged DACF/IDCF Common Grid Model (CGM)', 'FIDx-620', [MIN]),
        (1, 'Reference Program (RefProg)', 'FIDx-632', [MIN]),
        (1, 'Initial FB Domain (RefProg Bal)', 'FIDx-645', [MIN]),
        (1, 'Real Generation and Load Shift Keys (GLSK)', 'FIDx-657', [MIN]),
        (1, 'CGM Data Quality Check', 'FIDx-659', [MIN]),
        (1, 'Individual Filtered Critical Branches (CB)', 'FIDx-665', [MIN]),
        (1, 'Vertices of Initial FB Domain / CB Validation file ATC', 'FIDx-701_ATC', [MIN]),
        (1, 'Plik ze środkami zaradczymi z aplikacji KreatorDACF_CGMES', 'XIDx_RA', [MIN]),
        (0, 'IVA_ATC', 'FIDx-710_ATC', [MIN]),
        (0, 'Raporty IDx ATC z Perun', 'RAP_PERUN_IDx_ATC', [SFTP]),
        ('G', 'ATC Based Validation', 'FIDx-928', [CCT, CCV]),
        (1, 'Initial FB Domain (RefProg Bal)', 'FIDx-645', [MIN]),
        (1, 'IVA_ATC', 'FIDx-710_ATC', [MIN]),
        (1, 'Initial Intraday ATCs', 'FIDx-882', [MIN]),
    ]),
    ('IDCC(x) — Allocation Constraints', [
        (0, 'AC', 'FIDx-831', [CCT, CCV]),
    ]),
    ('IDCC(x) — Finalne wyniki NTC z procesu IDCC', [
        (0, 'Final Intraday NTC', 'FIDx-921', [SFTP]),
    ]),
]

PULPIT_A = [
    ('IDCC(a) — ATC Based Validation', [(0, 'ATC Based Validation', 'FID1-928', [CCT, CCV])]),
    ('IDCC(a) — Allocation Constraints', [(0, 'AC', 'FID1-831', [CCT, CCV])]),
    ('IDCC(a) — Finalne wyniki NTC', [(0, 'Final Intraday NTC', 'FID1-921', [SFTP])]),
    ('IDCC(a) — Shadow Auction', [(0, 'MD250', 'FID1-250', [SFTP])]),
]

ITERS = ['IDCC(b)', 'IDCC(c)', 'IDCC(d)']
PREFIX = {'IDCC(a)': 'FID1', 'IDCC(b)': 'FID2', 'IDCC(c)': 'FID3C', 'IDCC(d)': 'FID3', 'IDCC(e)': 'FID3'}


def render_pulpit(spec, universal=True, times=True, iteracja='IDCC(a)'):
    """Renderuje pulpit w układzie ekranu CCM.

    universal=True: godziny jako <code>gg:mm</code> (wzorzec dla IDCC(b)–(e)).
    universal=False: konkretne godziny wskazanej iteracji."""
    ths = ''.join(f'<th class="chan">{esc(l)}</th>' for _, l in COLS)
    tcols = ('<th class="t">Target<br>End Time</th><th class="t">Critical<br>End Time</th>'
             '<th class="t">Wersja</th>') if times else ''
    rows = []
    for area, items in spec:
        rows.append(f'<tr class="area-hdr"><td colspan="{4 + (3 if times else 0) + len(COLS)}">{esc(area)}</td></tr>')
        first = True
        for lvl, name, code, chans in items:
            cls = {'G': 'grp', 1: 'sub', 0: 'std'}[lvl]
            arrow = '<span class="arw">▲</span> ' if lvl == 'G' else ('<span class="tree">└▸</span> ' if lvl == 1 else '')
            areacell = f'<td class="areacol" rowspan="{len(items)}">{esc(area)}</td>' if first else ''
            first = False
            tt = ''
            if times:
                ucode = 'FIDx-710_BACKUP' if name == 'IVA Backup' else univ(code)
                t = times_row(ucode, name) or times_row(ucode)
                if universal:
                    tt = '<td class="t">gg:mm</td><td class="t">gg:mm</td><td class="t">n</td>'
                else:
                    v = t.get(iteracja)
                    tt = (f'<td class="t">{esc(v[0])}</td><td class="t">{esc(v[1])}</td>'
                          f'<td class="t">{esc(v[2])}</td>') if v else (
                        '<td class="t">—</td><td class="t">—</td><td class="t">—</td>')
            cells = ''.join(
                f'<td class="chan">{"<span class=chip></span>" if k in chans else ""}</td>' for k, _ in COLS)
            rows.append(f'<tr class="{cls}">{areacell}<td class="flow">{arrow}{esc(name)}</td>'
                        f'<td class="code">{esc(code)}</td>{tt}{cells}</tr>')
    return (f'<div class="pulpit-wrap"><table class="pulpit">'
            f'<thead><tr><th>Nazwa obszaru</th><th>Nazwa przepływu</th><th>Kod</th>{tcols}{ths}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


COLKEY = {lab: k for k, lab in COLS}
PULPIT_ROW = {}          # kod → (nazwa przepływu, aktywne kolumny); pierwszy wpis z pulpitu wygrywa
for _spec in (PULPIT, PULPIT_A):
    for _area, _items in _spec:
        for _lvl, _name, _code, _chans in _items:
            PULPIT_ROW.setdefault((univ(_code), _name), (_area, _chans))


PROF2COLS = {'2CCT': {CCT, CCV}, '3COL': {CCT, CCV, MIN}, '2MS': {MIN, SFTP},
             'MIN': {MIN}, 'SFTP': {SFTP}}


def check_pulpit_cols():
    """Kolumny wiersza pulpitu muszą zgadzać się z profilem pozycji z katalogu źródłowego.

    Rozjazd oznacza kafelek pokazany w niewłaściwym kanale, czyli błędną instrukcję.
    """
    bad = []
    for spec in (PULPIT, PULPIT_A):
        for area, items in spec:
            for lvl, name, code, chans in items:
                # IVA Backup dzieli kod z IVA, ale jest osobną pozycją katalogu (jak w times_row)
                u = 'FIDx-710_BACKUP' if name == 'IVA Backup' else univ(code)
                prof = (meta_row(u, name) or meta_row(u)).get('profil')
                want = PROF2COLS.get(prof)
                if want and set(chans) != want:
                    bad.append(f'{name} ({code}): pulpit={sorted(chans)}, profil {prof}={sorted(want)}')
    return sorted(set(bad))


def real_state(code, want):
    """Stan z katalogu o dokładnie takim zestawie kolumn i statusów ({klucz kolumny: ENUM})."""
    for s in UHINTS.get(code, {}).get('states', []):
        got = {COLKEY[c]: e for c, e in s['cols'] if c in COLKEY}
        if got == want:
            return s
    return None


def pulpit_event(tytul, wiersze, wstep=''):
    """Wycinek pulpitu ze stanami kafelków dla jednego zdarzenia.

    wiersze: [(kod, nazwa przepływu, {klucz kolumny: ENUM})]. Każdy zestaw musi istnieć
    w katalogu stanów (asercja), więc w dokumencie nie pojawia się kombinacja nierealna;
    opis sytuacji brany jest z tego samego wpisu katalogu.
    """
    ths = ''.join(f'<th class="chan">{esc(l)}</th>' for _, l in COLS)
    rows = []
    for code, name, want in wiersze:
        st = real_state(code, want)
        assert st, f'stan spoza katalogu: {code} {want}'
        assert (code, name) in PULPIT_ROW, f'wiersz spoza pulpitu: {code} / {name}'
        cells = ''
        for k, lab in COLS:
            en = want.get(k)
            cells += (f'<td class="chan">{tile_only(en, f"{lab}: {STATUS_PL.get(en, (en,))[0]}")}</td>'
                      if en else '<td class="chan"></td>')
        anchor = 'st-' + re.sub(r'[^A-Za-z0-9]+', '-', code)
        rows.append(f'<tr><td class="flow">{esc(name)}</td>'
                    f'<td class="code"><a href="#{anchor}">{esc(code)}</a></td>{cells}'
                    f'<td class="sit">{esc(st["sit"])}</td></tr>')
    w = f'<p>{wstep}</p>' if wstep else ''
    return (f'<div class="evp"><h5>{esc(tytul)}</h5>{w}<div class="pulpit-wrap">'
            f'<table class="pulpit evtab"><thead><tr><th>Nazwa przepływu</th><th>Kod</th>{ths}'
            f'<th>Sytuacja wg katalogu stanów</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></div>')


def render_times_matrix():
    """Macierz TET/CET dla każdej pozycji uniwersalnego pulpitu w podziale na iteracje."""
    seen, rows = set(), []
    for area, items in PULPIT:
        for lvl, name, code, chans in items:
            key = (code, name)
            if key in seen:
                continue
            seen.add(key)
            ucode = 'FIDx-710_BACKUP' if name == 'IVA Backup' else code
            t = times_row(ucode, name) or times_row(code, name) or times_row(code)
            cells = []
            for it in ITERS:
                v = t.get(it)
                cells.append(f'<td>{esc(v[0])} / {esc(v[1])}</td>' if v else '<td class="na">—</td>')
            prof = (meta_row(ucode, name) or meta_row(univ(code), name)).get('profil', '—')
            rows.append(f'<tr><td class="flow">{esc(name)}</td><td class="code">{esc(code)}</td>'
                        f'<td class="prof">{esc(prof)}</td>{"".join(cells)}</tr>')
    return ('<table class="ref times"><thead><tr><th>Nazwa przepływu</th><th>Kod uniwersalny</th>'
            '<th>Profil</th><th>IDCC(b) — FID2</th><th>IDCC(c) — FID3C</th><th>IDCC(d) — FID3</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


# ══════════════════════════════════════════════════════════════════════════
# 3. KATALOG CZYNNOŚCI PROCESU
#    typ: A = automatyczna, D = dyspozytorska (kontrolna), F = fallback / awaryjna
# ══════════════════════════════════════════════════════════════════════════
def A(id_, tytul, kto, opis, pulpit='', stan='', **kw):
    return dict(typ='A', id=id_, tytul=tytul, kto=kto, opis=opis, pulpit=pulpit, stan=stan, **kw)


def D(id_, tytul, opis, pulpit='', stan='', **kw):
    return dict(typ='D', id=id_, tytul=tytul, kto='Dyspozytor PSE', opis=opis, pulpit=pulpit, stan=stan, **kw)


def F(id_, tytul, warunek, dzialanie, kod='', ref='', kto='Dyspozytor PSE', termin='',
      kryterium='', eskalacja=''):
    """Czynność fallbackowa.

    Poza warunkiem uruchomienia i działaniem każdy fallback podaje cztery rzeczy, bez których
    procedura nie daje się rozliczyć: kto wykonuje, do kiedy, po czym poznać, że sprawa jest
    zamknięta, i kogo powiadomić, gdy działanie nie skutkuje.
    """
    return dict(typ='F', id=id_, tytul=tytul, warunek=warunek, dzialanie=dzialanie, kod=kod,
                ref=ref, kto=kto, termin=termin, kryterium=kryterium, eskalacja=eskalacja)


# domyślna eskalacja: poziom 3 obowiązuje przy każdym działaniu backupowym
ESK_ZGLOSZENIE = 'Zgłoszenie do CIZ, WPO i PSE Innowacje (<a href="#role">poziom 3</a>).'
ESK_CCC = ('Telefon do CCC (<a href="#role">poziom 2</a>), następnie zgłoszenie do CIZ, WPO '
           'i PSE Innowacje.')
ESK_USY = ('Zgłoszenie do USY (<a href="#role">poziom 2</a>), następnie do CIZ, WPO '
           'i PSE Innowacje.')
ESK_ADMIN = ('Zgłoszenie do administratora CCM (<a href="#role">poziom 2</a>), następnie do CIZ, '
             'WPO i PSE Innowacje.')


FAZY_BCD = [
    dict(
        id='F0', nazwa='Faza 0 — Przygotowanie dyżuru',
        wstep='<p>Czynności przed startem każdej iteracji IDCC(b)/(c)/(d). Nie mają odzwierciedlenia w pulpicie, warunkują prowadzenie procesu.</p>',
        czynnosci=[
            D('D0.1', 'Otwarcie pulpitu dyspozytorskiego',
              'Zaloguj się do CCM (<code>https://ccm.spsm.pse.pl</code>), otwórz pulpit „IDCC FB Pulpit dyspozytorski" '
              '(ikona 👁), ustaw właściwą <strong>dobę handlową (Business Day)</strong> i tryb odświeżania '
              '<strong>szybki (30 s)</strong> — na czas okna walidacji <strong>ultraszybki (10 s)</strong>.',
              pulpit='cały pulpit', stan='pulpit otwarty na właściwym BD', ref='#c1'),
            D('D0.2', 'Weryfikacja dostępu do narzędzi',
              'Potwierdź aktywny dostęp do wszystkich narzędzi dyżuru:'
              '<ul>'
              '<li><strong>Perun4V</strong> (<code>lccv.tscnet.eu</code>, Local Login)</li>'
              '<li><strong>MinIO</strong> (<code>minio-gui.pse.pl</code>)</li>'
              '<li><strong>Core CC Tool</strong> (Message Viewer, Manual Upload)</li>'
              '<li><strong>ZP</strong> (bilans AC)</li>'
              '<li>skrzynka <code>kdm6@pse.pl</code></li>'
              '</ul>'
              'Brak któregokolwiek dostępu oznacza ryzyko '
              '<a href="#R01">R01</a>/<a href="#R03">R03</a>/<a href="#R11">R11</a>/<a href="#R15">R15</a>/'
              '<a href="#R20">R20</a>/<a href="#R25">R25</a>. Zgłoś je przed startem iteracji.',
              stan='wszystkie narzędzia dostępne'),
            D('D0.3', 'Włączenie powiadomień przeglądarki',
              'Sprawdź, że powiadomienia dla witryny CCM są <strong>Dozwolone</strong> i wykonaj '
              '<strong>Test powiadomień</strong>. Powiadomienie informuje o konieczności weryfikacji statusu '
              '(np. „konieczna weryfikacja statusu FIDx-710").',
              stan='powiadomienia poprawnie skonfigurowane', ref='#c4'),
            D('D0.4', 'Koordynacja stanowisk',
              'Pulpit CCM nie blokuje równoległej pracy dwóch dyspozytorów na tej samej dobie. '
              'Przed każdą ręczną wysyłką potwierdź z drugim stanowiskiem, że czynność nie jest duplikowana.',
              stan='ustalony podział czynności'),
        ],
        fallbacki=[
            F('F0.1', 'Brak dostępu do CCM', 'Strona CCM nie ładuje się / błąd logowania.',
              'Sprawdź VPN i inną przeglądarkę → zgłoś (CIZ, WPO, PSE-I) → monitoruj proces bezpośrednio: '
              'CCCt Message Viewer (statusy), MinIO GUI (pliki), Perun4V (obliczenia), kdm6 (raporty CCA). '
              'Wysyłki wykonuj przez <strong>P01 — Manual Upload w CCCt</strong>.', ref='#R01',
              kto='Dyspozytor PSE',
              termin='Niezwłocznie; monitoring zastępczy prowadź do końca iteracji.',
              kryterium='Pulpit CCM otwiera się i pokazuje aktualne stany albo monitoring zastępczy w CCCt, '
              'MinIO i Perun4V obejmuje wszystkie pozycje iteracji.'),
            F('F0.2', 'Brak dostępu do Core CC Tool', 'Brak GUI / brak Message Viewer i Manual Upload.',
              'Monitoruj proces w CCM; potwierdzaj stan telefonicznie z CCC. Wymiana danych kanałem alternatywnym '
              'wyłącznie po uzgodnieniu z CCC. Zgłoś.', ref='#R03',
              kto='Dyspozytor PSE',
              termin='Niezwłocznie, przed najbliższą bramką TET.',
              kryterium='Stan plików potwierdzony w CCM i telefonicznie z CCC.',
              eskalacja=ESK_USY),
        ]),

    dict(
        id='F1', nazwa='Faza 1 — TSO Data Gathering (dane wejściowe PSE)',
        obszar='IDCC(x) — Dane wejściowe Initial TSO receiving',
        wstep='<p>PSE dostarcza do Core CC Tool komplet własnych danych wejściowych.</p><ul class="kv"><li><b>Pliki obowiązkowe:</b> GLSK (<code>FIDx-607</code>) i CBCORA (<code>FIDx-617</code>).</li><li><b>Kontrola dyspozytora:</b> po dwa zielone kafelki na każdym z plików przed TET.</li><li><b>Skutek braku przed CET:</b> zastąpienie danych (replacement) lub Fallback Domain dla całej doby.</li></ul>',
        img=['screens/ccm/ccm-047.png', 'screens/ccm/ccm-048.png',
             'screens_kreatoridcf/11_ccm_weryfikacja.png', 'screens/ccm/ccm-049.png'],
        podpisy={
            'screens/ccm/ccm-047.png': 'IDCC(b): wiersz GLSK FID2-607, oba kafelki zielone (stan docelowy)',
            'screens/ccm/ccm-048.png': 'IDCC(b): wiersz CBCORA FID2-617, walidacja bez potwierdzenia (czerwone „?")',
            'screens_kreatoridcf/11_ccm_weryfikacja.png':
                'IDCC(c): weryfikacja GLSK/CBCORA/RA dla FID3C po publikacji z Kreatora IDCF',
            'screens/ccm/ccm-049.png': 'IDCC(b) wyłącznie: wiersz 24 modele IGM (DACF_IGM_UCT), kafelek czerwony',
        },
        gal=[('Publikacja plików wejściowych w Kreatorze IDCF — krok po kroku', 'screens_kreatoridcf/',
              'Wybór plików GLSK (.uct) i CBCORA (.epc), publikacja przez Connector, log publikacji '
              'i weryfikacja na pulpicie CCM.')],
        czynnosci=[
            A('A1.1', 'Generowanie plików wejściowych w Kreatorze', 'Kreator (automat / Monitor)',
              'Dla <strong>IDCC(b)</strong> pliki generuje <strong>KreatorDACF&amp;2DAF_CGMES</strong>; dla '
              '<strong>IDCC(c)/(d)/(e)</strong> — <strong>KreatorIDCF_CGMES</strong>. Powstają: '
              '<strong>GLSK (FIDx-607)</strong> — klucze rozdziału generacji/obciążenia strefy PL, '
              '<strong>CBCORA (FIDx-617)</strong> — lista CNEC PSE z wyłączeniami, '
              '<strong>RA (XIDx_RA)</strong> — środki zaradcze. Publikacja przyciskiem „Publikuj Connector".',
              stan='pliki wygenerowane i opublikowane'),
            A('A1.2', 'Transport do CCCt i na MinIO', 'Connector 2.0 / ECP-EDX',
              'Connector 2.0 przekazuje GLSK i CBCORA przez ECP/EDX do Core CC Tool oraz kopiuje pliki na MinIO. '
              'Format CB: XML lub XLSX przez konwerter CBCORA. Słownik CO aktualizowany w GUI CCt '
              '(synchronizacja DACC→IDCC o D-1 15:00).',
              pulpit='GLSK / CBCORA — kolumna <em>CCtool wysł.</em>', stan='kafelek CCtool wysł. → zielony'),
            A('A1.3', 'Walidacja i ACK w CCCt', 'Core CC Tool',
              'CCCt waliduje plik i odsyła potwierdzenie ACK. Komunikat pozytywny: „Message fully accepted".',
              pulpit='GLSK / CBCORA — kolumna <em>CCtool zwalid.</em>', stan='kafelek CCtool zwalid. → zielony'),
            A('A1.4', 'Eksport modeli IGM do RCC', 'TSO Data Preparation / sFTP',
              '24 indywidualne modele sieci (<strong>DACF_IGM_UCT</strong>) trafiają na serwer Swissgrid → TSCNET '
              'przed target run DACF/IDCF. Wiersz „24 modele IGM" występuje na pulpicie <strong>IDCC(b)</strong> '
              '(kolumna sFTP/ZP wysł.); dla IDCC(a) modele nie są wymagane.',
              pulpit='24 modele IGM — kolumna <em>sFTP/ZP wysł.</em> (tylko IDCC(b))',
              stan='kafelek sFTP/ZP wysł. → zielony'),
            D('D1.1', 'Kontrola dostarczenia GLSK i CBCORA',
              'W obszarze „Dane wejściowe Initial TSO receiving" sprawdź oba wiersze. Stan poprawny: '
              '<strong>CCtool wysł. = zielony</strong> i <strong>CCtool zwalid. = zielony</strong> przed TET. '
              'Kafelek pomarańczowy oznacza, że do TET zostało mniej niż 30 min i dokumentu nadal nie ma.',
              pulpit='GLSK FIDx-607, CBCORA FIDx-617', stan='2 × zielony w obu wierszach'),
            D('D1.2', 'Odczyt komunikatu kafelka',
              'Najedź kursorem na kafelek — dymek pokazuje nazwę i wersję pliku oraz treść ACK. '
              'Kliknij LPM → <strong>Informacje</strong>, aby odczytać rozmiar, lokalizację MinIO i datę dostarczenia.',
              stan='treść ACK i rozmiar pliku odczytane dla każdej pozycji ze statusem innym niż zielony',
              ref='#c6'),
        ],
        fallbacki=[
            F('F1.1', 'Auto-skrypt Kreatora zgłosił błąd',
              'Monitor sygnalizuje BŁĄD generowania GLSK/CBCORA/RA.',
              'Uruchom <strong>ręczną procedurę generowania w KreatorIDCF</strong> '
              '(Generowanie GLSK + CBCORA + RA, publikacja przez „Publikuj Connector"), następnie zweryfikuj '
              'pojawienie się kafelków w CCM.', ref='#R21',
              kto='Dyspozytor PSE',
              termin='Do bramki TET pozycji GLSK i CBCORA (FIDx-607, FIDx-617).',
              kryterium='Kafelki GLSK i CBCORA zielone w CCM, log publikacji Kreatora bez błędów.'),
            F('F1.2', 'Brak pliku obowiązkowego przed CET', 'Kafelek pomarańczowy → czerwony; CCC dzwoni do PSE.',
              'Dostarcz plik przed CET: pobierz aktualną wersję ze źródła (Kreator / dysk) i wyślij '
              '<strong>PPM → Wyślij</strong> w CCM. Po CET — <strong>PPM → Wyślij po CET</strong>.',
              kod='ID2_6 / ID3C_6 / ID3_6 (mail #4)', ref='#c9',
              kto='Dyspozytor PSE',
              termin='Przed CET pozycji; po CET wyłącznie tryb „Wyślij po CET".',
              kryterium='Kafelek pozycji ciemnozielony W, po napłynięciu ACK zielony.',
              eskalacja=ESK_CCC),
            F('F1.3', 'Brak lub błędny indywidualny GLSK / CB / EC PSE',
              'CCCt odrzuca plik albo plik nie dotarł do fazy TSO data merging.',
              'PSE proponuje CCC <strong>strategię zastąpienia (replacement)</strong> danymi z innej doby lub '
              'poprawia i wysyła ponownie. Brak rozstrzygnięcia → doba zablokowana / proces liczony '
              'z <strong>Fallback Domain</strong>.', kod='ID2_7, ID2_8, ID2_9 (mail #3)',
              kto='Dyspozytor PSE i CCC',
              termin='Przed startem fazy TSO data merging.',
              kryterium='CCC potwierdza przyjęcie danych zastępczych albo poprawiony plik ma status Processed '
              'w CCCt.',
              eskalacja=ESK_CCC),
            F('F1.4', 'ACK negatywny', 'Kafelek CCtool zwalid. czerwony z kodem błędu.',
              'Odczytaj kod w dymku lub w CCCt Message Viewer: <strong>20</strong> — bramka zamknięta (sprawdź TET/CET, '
              'zgłoś do admina CCCt); <strong>21</strong> — wersja nie wyższa od zapisanej (podbij wersję i wyślij ponownie); '
              '<strong>30</strong> — niezgodny rozmiar pliku; „invalid timeSeries / MTU rules" — popraw strukturę pliku.',
              ref='#ack',
              kto='Dyspozytor PSE',
              termin='Przed CET pozycji.',
              kryterium='Kolumna CCtool zwalid. zielona albo status ręczny R nadany po potwierdzeniu pliku w '
              'Message Viewer.',
              eskalacja=ESK_USY),
            F('F1.5', 'Awaria EDX/ECP na trasie PSE ↔ CCCt', 'Pliki nie docierają do CCCt mimo poprawnego wygenerowania.',
              'Zgłoś do USY/CCC i <strong>ręcznie wgraj dane</strong> do CCCt (Message Viewer → Manual Upload) '
              'albo prześlij pliki do CCC mailem.', kod='ID2_24 / ID3C_22 / ID3_24', ref='#P01',
              kto='Dyspozytor PSE',
              termin='Przed CET pozycji.',
              kryterium='Plik widoczny w CCCt Message Viewer ze statusem Processed.',
              eskalacja=ESK_USY),
        ]),

    dict(
        id='F2', nazwa='Faza 2 — CGM merging, RefProg, Initial FB Computation (składowe paczki)',
        obszar='IDCC(x) — Individual Validation (składowe agregatu)',
        wstep='<p>Fazy centralne po stronie Coreso, CCCt i FBPCM. PSE nie wykonuje w nich czynności wykonawczych.</p><ul class="kv"><li><b>Wejście PSE:</b> produkty zapisywane przez Connector 2.0 na MinIO jako składowe paczki <code>PERUN_IDx</code>.</li><li><b>Kontrola dyspozytora:</b> sprawdź kompletność składowych i rozmiary plików.</li></ul>',
        czynnosci=[
            A('A2.1', 'Scalenie IGM → CGM i kontrola jakości', 'Coreso / CCCt',
              'Powstają: <strong>Merged DACF/IDCF Common Grid Model (FIDx-620)</strong> i raport '
              '<strong>CGM Data Quality Check (FIDx-659)</strong>. Paczka merging dostarczana jest '
              '<strong>3× dla IDCC(b)</strong> i <strong>2× dla IDCC(c)/(d)</strong>.',
              pulpit='FIDx-620, FIDx-659 — kolumna <em>MinIO</em>', stan='kafelki MinIO → zielone'),
            A('A2.2', 'Scalenie danych TSO', 'Core CC Tool',
              'CCCt scala dane wszystkich TSO i odsyła: <strong>Merged GLSK (FIDx-610)</strong>, Merged EC, '
              'Merged CB, Merged RA Settings, Merged AAC. Produkty indywidualne PSE: '
              '<strong>Real GLSK (FIDx-657)</strong> i <strong>Individual Filtered CB (FIDx-665)</strong>. '
              'Po Data Quality Check PSE może poprawić i ponownie wysłać własne pliki.',
              pulpit='FIDx-610, FIDx-657, FIDx-665 — <em>MinIO</em>', stan='kafelki MinIO → zielone'),
            A('A2.3', 'Obliczenie programu referencyjnego', 'Core CC Tool',
              'Na bazie AAC i grid model wyznaczany jest <strong>RefProg (FIDx-632)</strong> — założone pozycje '
              'netto per strefa; dystrybuowany do PSE.',
              pulpit='FIDx-632 — <em>MinIO</em>', stan='kafelek MinIO → zielony'),
            A('A2.4', 'Initial flow-based computation', 'FBPCM',
              'Produkty: <strong>Initial FB Domain (FIDx-645)</strong>, <strong>Vertices of Initial FB Domain '
              '(FIDx-701)</strong>, <strong>Initial Intraday ATCs (FIDx-882)</strong> — wejście do walidacji.',
              pulpit='FIDx-645, FIDx-701, FIDx-882 — <em>MinIO</em>', stan='kafelki MinIO → zielone'),
            A('A2.5', 'Zapis składowych na MinIO', 'Connector 2.0',
              'Connector 2.0 pobiera wszystkie składowe i zapisuje je na MinIO w ścieżce '
              '<code>perun/ID_FBCC/in/yyyy-mm-dd/</code>. Do składowych dołączany jest plik środków zaradczych '
              '<strong>XIDx_RA</strong> z Kreatora.',
              pulpit='agregat „Paczka ZIP IDx do Perun"', stan='9 składowych zielonych'),
            D('D2.1', 'Kontrola kompletności składowych',
              'Rozwiń agregat <strong>Paczka ZIP IDx do Perun</strong> (strzałka ▲/▼ przy wierszu) i sprawdź, '
              'czy wszystkie <strong>9 składowych</strong> ma zielony kafelek MinIO: 610, 620, 632, 645, 657, 659, '
              '665, 701 oraz XIDx_RA. Kolor nagłówka agregatu odzwierciedla najgorszy stan składowej.',
              pulpit='agregat PERUN_IDx (rozwinięty)', stan='komplet składowych zielonych', ref='#c7'),
            D('D2.2', 'Weryfikacja rozmiarów plików',
              'Kafelek z oznaczeniem <strong>„!"</strong> oznacza plik dostarczony, ale mniejszy od minimum. '
              'LPM → <strong>Informacje</strong> pokazuje rozmiar rzeczywisty i wymagany.',
              stan='brak oznaczeń „!"', ref='#c6'),
        ],
        fallbacki=[
            F('F2.1', 'Za mały plik składowej (czerwony „!")', 'Kafelek z „!"; w oknie Informacje rozmiar poniżej minimum.',
              'Scenariusz <strong>B2</strong>: LPM na kafelek → „Informacje" → zanotuj numer pliku → CCCt Message Viewer '
              '→ wpisz numer (<strong>665</strong> = CB, <strong>620</strong> = CGM, <strong>701</strong> = Vertices) '
              '→ Apply → pobierz plik (Sender = PSE) → CCM: LPM na składową → Wyślij. Po CET użyj „Wyślij po CET".',
              ref='#B2',
              kto='Dyspozytor PSE',
              termin='Przed CET paczki PERUN_IDx.',
              kryterium='Składowa ma status W lub zielony, rozmiar w oknie „Informacje" zgodny z wymaganym, '
              'agregat przeliczony.'),
            F('F2.2', 'Brak składowej (kafelek szary / czarny)',
              'Agregat czarny lub czerwony; po rozwinięciu widoczne szare kafelki składowych.',
              'Scenariusz <strong>B3</strong>: pobierz brakujące składowe z CCCt Message Viewer '
              '(numery 610, 620, 632, 645, 657, 659, 665, 701) → w CCM wyślij każdą składową → gdy wszystkie zielone, '
              'Connector automatycznie zbuduje paczkę ZIP.', ref='#B3',
              kto='Dyspozytor PSE',
              termin='Przed CET paczki PERUN_IDx.',
              kryterium='Komplet dziewięciu składowych zielony, agregat zbudowany ponownie.'),
            F('F2.3', 'Fallback centralny na części TS', 'Mail z CCC z listą TS objętych fallbackiem.',
              'Bez działań PSE — przyjąć do wiadomości i odnotować w dokumentacji dyżuru.',
              kod='ID2_11 / ID2_13 (mail #5)',
              kto='CCC (TSCNET / Coreso)',
              termin='Nie dotyczy: brak czynności wykonawczych PSE.',
              kryterium='Wpis w karcie A.4 z listą timestampów objętych fallbackiem.'),
        ]),

    dict(
        id='F3', nazwa='Faza 3 — Individual Validation FBA (paczka → Perun4V → IVA)',
        obszar='IDCC(x) — Individual Validation',
        wstep='<p>Kluczowy krok PSE: samodzielna walidacja wyniku initial FB pod kątem bezpieczeństwa obszaru PSE i korekta domeny plikiem IVA (<code>FIDx-710</code>).</p><ul class="kv"><li><b>Działanie IVA:</b> zmniejsza RAM na CNEC-ach PSE.</li><li><b>Ograniczenia wartości:</b> wyłącznie dodatnie; redukcja musi zapewnić nieujemny RAM.</li><li><b>Okno walidacji:</b> 40 min, zawsze co najmniej 25 min, także przy opóźnieniu.</li></ul>',
        img=['screens/ccm/ccm-143.png', 'screens/ccm/ccm-148.png', 'screens/ccm/ccm-127.png',
             'screens/ccm/ccm-129.png'],
        podpisy={
            'screens/ccm/ccm-143.png': 'IDCC(c): kanały statusu IVA i IVA Backup dla ID3C',
            'screens/ccm/ccm-148.png': 'IDCC(c): statusy kanałów IVA po wysyłce backupu (ID3C)',
            'screens/ccm/ccm-127.png': 'IDCC(b): raport RAP_PERUN_ID2 wysłany',
            'screens/ccm/ccm-129.png': 'IDCC(c): raport RAP_PERUN_ID3C wysłany',
        },
        czynnosci=[
            A('A3.1', 'Zbudowanie paczki ZIP dla Perun4V', 'Connector 2.0',
              'Z kompletnych składowych Connector 2.0 buduje paczkę <strong>PERUN_IDx</strong> i zapisuje ją na MinIO '
              '(<code>perun/ID_FBCC/in/yyyy-mm-dd/</code>). Maska: '
              '<code>PSE_RRRRMMDD_IDx_v*_input_validation_IDx.zip</code>.',
              pulpit='PERUN_IDx — kolumna <em>MinIO</em>', stan='kafelek MinIO → zielony'),
            A('A3.2', 'Transport paczki do Perun4V', 'sFTP@pse.pl',
              'Paczka jest przesyłana przez sFTP do Perun4V. Potwierdzeniem jest kafelek w kolumnie '
              '<strong>sFTP/ZP wysł.</strong> nagłówka agregatu.',
              pulpit='PERUN_IDx — kolumna <em>sFTP/ZP wysł.</em>', stan='kafelek sFTP/ZP wysł. → zielony'),
            A('A3.3', 'Obliczenia walidacyjne w Perun4V', 'Perun4V (TSCNET)',
              'Obliczenie uruchamiane automatycznie dla użytkownika <code>sFTP@pse.pl</code>. Analiza N-1 wyznacza '
              'możliwą redukcję RAM na przeciążonych CNEC-ach. Statusy: <em>Calculating</em> → '
              '<em>Successful</em> / <em>ERR-I</em> / <em>Process failed</em>.',
              stan='status Successful, komplet timestampów'),
            A('A3.4', 'Publikacja IVA i raportów', 'Connector 2.0',
              'Wynik <strong>IVA (FIDx-710)</strong> trafia do CCCt (kolumna CCtool wysł.) oraz na MinIO '
              '(<code>perun/ID_FBCC/out/yyyy-mm-dd/</code>); <strong>Raporty IDx z Perun</strong> '
              '(<strong>RAP_PERUN_IDx</strong>) trafiają na MinIO. Kopia IVA i raportów przekazywana jest do CCA.',
              pulpit='IVA FIDx-710 (CCtool wysł. + MinIO), RAP_PERUN_IDx (MinIO)',
              stan='kafelki zielone'),
            A('A3.5', 'Walidacja IVA w CCCt', 'Core CC Tool',
              'CCCt potwierdza przyjęcie IVA — kolumna <strong>CCtool zwalid.</strong>. IVA jest następnie stosowane '
              'na finalnej domenie FB (faza Final FB Computation).',
              pulpit='IVA FIDx-710 — <em>CCtool zwalid.</em>', stan='kafelek zielony'),
            A('A3.6', 'Wygenerowanie IVA BACKUP przez CCA', 'CCA',
              'Aplikacja CCA publikuje <strong>IVA BACKUP</strong> do <code>cca/ID_FBCC/out/[BD]/</code>. '
              '<strong>v1</strong> = backup na WSZYSTKIE timestampy; <strong>v2+</strong> = wyniki Perun uzupełnione '
              'backupem na niepoliczone TS. Orientacyjnie: v1 ~20:25 / v2+ ~20:45 (b), ~03:00 / ~03:30 (c), '
              '~09:00 / ~09:30 (d).',
              pulpit='agregat „IVA Backup" — <em>MinIO</em>', stan='kafelek zielony (backup dostępny)'),
            A('A3.7', 'Raport walidacyjny CCA na skrzynkę', 'CCA',
              'CCA wysyła raport dobowy na <code>kdm6@pse.pl</code>: policzone/niepoliczone TS, maksymalne wartości IVA, '
              'IVA na CNEC-ach. Kopia raportu również na MinIO.',
              stan='raport w skrzynce kdm6'),
            D('D3.1', 'Kontrola paczki FBA',
              'Agregat <strong>Paczka ZIP IDx do Perun</strong> — obie kolumny (<strong>MinIO</strong> i '
              '<strong>sFTP/ZP wysł.</strong>) zielone. To warunek uruchomienia obliczeń.',
              pulpit='PERUN_IDx', stan='2 × zielony'),
            D('D3.2', 'Kontrola obliczeń w Perun4V',
              'Zaloguj się do Perun4V (Local Login + akceptacja TSCNET Policy), wybierz typ <strong>ID CCCt</strong>, '
              'sprawdź Business Day i użytkownika <code>sFTP@pse.pl</code>. Komplet timestampów (F/S/R/Total): '
              '<strong>IDCC(b) 0/24/0/25</strong>, <strong>IDCC(c) 0/18/0/19</strong>, <strong>IDCC(d) 0/12/0/13</strong> '
              '— liczba Failed musi wynosić <strong>0</strong>. Uwaga na przesunięcie osi: '
              '<strong>01:30 w Perun4V = godzina 2 w CCCt</strong>.',
              stan='0 Failed, komplet TS'),
            D('D3.3', 'Kontrola pliku IVA',
              'Wiersz <strong>IVA (FIDx-710)</strong> — trzy kafelki zielone: CCtool wysł., CCtool zwalid., MinIO. '
              'To docelowy stan poprawny fazy.',
              pulpit='IVA FIDx-710', stan='3 × zielony'),
            D('D3.4', 'Kontrola raportów z Perun',
              'Wiersz <strong>Raporty IDx z Perun (RAP_PERUN_IDx)</strong> — kafelek MinIO zielony.',
              pulpit='RAP_PERUN_IDx', stan='zielony'),
            D('D3.5', 'Ocena raportu CCA',
              'W skrzynce <code>kdm6@pse.pl</code> odczytaj raport walidacyjny: sprawdź niepoliczone TS i wartości IVA, '
              'oceń zasadność korekt (osobno dla toru FBA i ATC). Brak raportu → sprawdź MinIO '
              '<code>cca/ID_FBCC/out/[BD]</code>.',
              stan='raport odczytany i oceniony'),
            D('D3.6', 'Decyzja o wysyłce IVA BACKUP',
              'Jeżeli obliczenia Perun4V nie dostarczyły kompletu wyników — wyślij backup: '
              '<strong>PPM na wierszu IVA Backup → „Wyślij do CCTool" → wpisz opis → Tak</strong>. '
              'Kolumna CCtool zwalid. zmienia się na zieloną po ok. 30 s. Wersja BACKUP musi być '
              '<strong>wyższa</strong> niż wersja IVA z Perun — przy równej lub niższej wysyłka jest zablokowana '
              '(ACK kod 40).',
              pulpit='IVA Backup', stan='CCtool zwalid. zielony', ref='#c12'),
        ],
        fallbacki=[
            F('F3.1', 'ERR-I — część timestampów niepoliczona',
              'Perun4V zwraca ERR-I dla podzbioru godzin; w Details kolumna [Result] pokazuje Failed TS.',
              'Zanotuj Failed TS (Status → Details; pamiętaj o przesunięciu 01:30 Perun = godz. 2 CCCt). '
              '<strong>Czekaj na IVA BACKUP v2+</strong> (Wersja ≥ 2 w CCM) — <strong>nie wysyłaj v1</strong>. '
              'Następnie PPM na IVA BACKUP → „Wyślij do CCTool" → opis (niepoliczone TS) → Tak. '
              'CCtool zwalid. zielony po ~30 s.', ref='#R09',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji IVA (FIDx-710).',
              kryterium='IVA BACKUP w wersji v2 lub wyższej wysłana, kolumna CCtool zwalid. zielona.',
              eskalacja=ESK_CCC),
            F('F3.2', 'Process failed — wszystkie timestampy niepoliczone',
              'Perun4V nie zwrócił wyniku dla żadnego TS.',
              'Sprawdź mail kdm6 i pulpit CCM: czy IVA BACKUP jest dostępna (kafelek zielony/fioletowy)? '
              '<strong>Tak</strong> → PPM → „Wyślij do CCTool" → opis „Process failed – v1" → Tak. '
              '<strong>Nie</strong> (kafelek szary) → <strong>natychmiast poinformuj CCC telefonicznie</strong>. '
              '⚠ W procesie IDCC <strong>nie ma fallbacku 20% Fmax</strong> — brak dalszych działań PSE.',
              ref='#R10',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji IVA (FIDx-710).',
              kryterium='IVA BACKUP v1 przyjęta przez CCCt: kolumna CCtool zwalid. zielona.',
              eskalacja=ESK_CCC),
            F('F3.3', 'Brak transferu sFTP (> 30 min od „sFTP wysł.")',
              'Paczka na MinIO zielona, ale obliczenie użytkownika sFTP@pse.pl nie pojawia się w Perun4V.',
              'Scenariusz <strong>B1</strong> (ręczne uruchomienie walidacji): '
              '(1) CCM: LPM na agregat PERUN_IDx → „Pobierz ZIP"; '
              '(2) Perun4V: Select timestamp date → wgraj ZIP → sprawdź BD i liczbę TS → „Estimate security reserve" '
              '→ komunikat „Calculation started"; '
              '(3) po zakończeniu pobierz wynik (F710 V lub Status → „Download output files") — plik FIDx-710; '
              '(4) CCM: LPM na IVA FIDx-710 → wyślij; LPM na Raporty IDx z Perun → wyślij; '
              '(5) powtórz cały cykl dla paczki ATC (PERUN_IDx_ATC).', ref='#B1',
              kto='Dyspozytor PSE',
              termin='W ciągu 30 minut od stwierdzenia braku transferu, nie później niż CET IVA.',
              kryterium='Obliczenie widoczne w Perun4V dla właściwej doby, IVA wysłana do CCCt.'),
            F('F3.4', 'Perun4V niedostępny', 'Brak logowania / brak listy obliczeń.',
              'Wyślij <strong>IVA BACKUP v1</strong> do CCTool. Gdy backup niedostępny — telefon do CCC '
              '(brak fallbacku 20% Fmax). Zgłoś niedostępność narzędzia.', ref='#R11',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji IVA.',
              kryterium='IVA BACKUP v1 przyjęta przez CCCt albo CCC potwierdza tryb zastępczy.',
              eskalacja=ESK_CCC),
            F('F3.5', 'Awaria ECP/EDX — ręczny upload IVA do CCCt',
              'IVA istnieje na MinIO, ale nie dociera do CCCt.',
              'Scenariusz <strong>B4</strong>: MinIO → <code>perun/ID_FBCC/out/yyyy-mm-dd</code> → pobierz plik '
              'FIDx-710 → CCCt → Message Viewer → „Manual Upload" → wskaż plik → „Upload file" → odśwież → '
              'Message Definition <strong>310</strong> → Apply → dla sendera PSE status <strong>Processed</strong>.',
              ref='#B4',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji IVA.',
              kryterium='Plik F310 ze statusem Processed w Message Viewer dla sendera PSE.',
              eskalacja=ESK_USY),
            F('F3.6', 'Niezgodność wersji IVA / IVA BACKUP',
              'Kafelek IVA Backup zielony z pulsującą czerwoną obwódką — backup ma numer wersji wyższy niż IVA z Perun.',
              'Porównaj wersje IVA i IVA BACKUP w CCM. Sprawdź w raporcie CCA, czy backup uzupełnia niepoliczone TS. '
              'Wysyłaj backup wyłącznie wtedy, gdy wynik Perun jest niekompletny. Zgłoś rozbieżność.', ref='#R24',
              kto='Dyspozytor PSE',
              termin='Przed wysyłką backupu, do CET pozycji IVA.',
              kryterium='Wersja IVA BACKUP wyższa niż wersja IVA z Perun4V, wysyłka przyjęta bez komunikatu o '
              'niższej wersji.'),
            F('F3.7', 'Wyłączenie awaryjne elementu sieci',
              'W trakcie okna walidacji pojawia się wymuszone wyłączenie nieujęte w modelu.',
              'Perun4V: Configurations → dodaj Additional NEC / outage → uruchom obliczenia ponownie → '
              'wynik IVA w wyższej wersji. Poinformuj CCC.', ref='#R14',
              kto='Dyspozytor PSE',
              termin='W oknie walidacji, przed CET pozycji IVA.',
              kryterium='Ponowne obliczenie w Perun4V uwzględnia wyłączenie, IVA wysłana do CCCt.'),
            F('F3.8', 'Kill procesu przez CCC', 'CCC przerywa proces dla danej doby.',
              'Nie podejmuj działań — czekaj na instrukcje CCC. Odnotuj w dokumentacji dyżuru.',
              kto='CCC (TSCNET / Coreso)',
              termin='Nie dotyczy: brak czynności wykonawczych PSE.',
              kryterium='Wpis w karcie A.4 i potwierdzenie dalszych instrukcji od CCC.'),
        ]),

    dict(
        id='F4', nazwa='Faza 4 — Walidacja domeny ATC (tor równoległy)',
        obszar='IDCC(x) — Walidacja domeny ATC',
        wstep='<p>Tor ATC biegnie równolegle do toru FBA.</p><ul class="kv"><li><b>Własne elementy toru:</b> paczka, obliczenie w Perun4V, plik zwrotny.</li><li><b>Zasada walidacji:</b> ustaw maksymalne ATC na granicach zorientowanych PSE; gdy oba TSO podają wartość, obowiązuje niższa.</li><li><b>Plik zwrotny:</b> ATC Based Validation (<code>FIDx-928</code>) publikuje CCCt do TSO, TSO go nie wysyła.</li></ul>',
        img=['screens/ccm/ccm-062.png', 'screens/ccm/ccm-125.png', 'screens/ccm/ccm-126.png',
             'screens/ccm/ccm-050.png', 'screens/ccm/ccm-128.png', 'screens/ccm/ccm-130.png'],
        podpisy={
            'screens/ccm/ccm-062.png': 'Obszary walidacji domen FBA/LTA i ekstrakcji ATC na pulpicie',
            'screens/ccm/ccm-125.png': 'IDCC(b): plik FID2-710_ATC wysłany',
            'screens/ccm/ccm-126.png': 'IDCC(c): plik FID3C-710_ATC wysłany',
            'screens/ccm/ccm-050.png': 'IDCC(b): wiersz IVA_ATC FID2-710_ATC ze statusem szarym (przed wysyłką)',
            'screens/ccm/ccm-128.png': 'IDCC(b): raport RAP_PERUN_ID2_ATC wysłany',
            'screens/ccm/ccm-130.png': 'IDCC(c): raport RAP_PERUN_ID3C_ATC wysłany',
        },
        czynnosci=[
            A('A4.1', 'Wyznaczenie pliku Vertices/CB dla toru ATC', 'Core CC Tool / Connector 2.0',
              'Z RefProg (FIDx-632), Initial FB Domain (FIDx-645) i Initial Intraday ATCs (FIDx-882) powstaje '
              '<strong>Vertices of Initial FB Domain / CB Validation file ATC (FIDx-701_ATC)</strong>.',
              pulpit='agregat FIDx-701_ATC', stan='3 składowe + nagłówek zielone'),
            A('A4.2', 'Zbudowanie i transport paczki ATC', 'Connector 2.0 / sFTP',
              'Connector buduje paczkę <strong>PERUN_IDx_ATC</strong> (te same składowe co FBA, z podmienionym '
              '701 → 701_ATC), zapisuje na MinIO i przesyła przez sFTP do Perun4V.',
              pulpit='PERUN_IDx_ATC — <em>MinIO</em> + <em>sFTP/ZP wysł.</em>', stan='2 × zielony'),
            A('A4.3', 'Obliczenie IVA_ATC', 'Perun4V',
              'Perun4V wyznacza <strong>IVA_ATC (FIDx-710_ATC)</strong> i publikuje na MinIO.',
              pulpit='IVA_ATC FIDx-710_ATC — <em>MinIO</em>', stan='kafelek zielony'),
            A('A4.4', 'Raporty toru ATC', 'Perun4V / Connector 2.0',
              '<strong>Raporty IDx ATC z Perun (RAP_PERUN_IDx_ATC)</strong> trafiają na MinIO.',
              pulpit='RAP_PERUN_IDx_ATC — <em>MinIO</em>', stan='kafelek zielony'),
            A('A4.5', 'Centralna walidacja ATC i plik zwrotny', 'Core CC Tool',
              'CCCt prowadzi walidację ATC na podstawie 645, 710_ATC i 882 i publikuje wynik jako '
              '<strong>FIDx-928</strong>; Connector 2.0 przekazuje plik do CCM.',
              pulpit='ATC Based Validation FIDx-928 — <em>CCtool wysł.</em> + <em>CCtool zwalid.</em>',
              stan='2 × zielony w terminie TET'),
            D('D4.1', 'Kontrola paczki ATC',
              'Agregat <strong>Paczka ZIP IDx_ATC do Perun</strong> — MinIO i sFTP/ZP wysł. zielone; po rozwinięciu '
              'komplet 9 składowych.',
              pulpit='PERUN_IDx_ATC', stan='komplet zielony'),
            D('D4.2', 'Kontrola IVA_ATC i raportów ATC',
              'Wiersze <strong>IVA_ATC</strong> i <strong>Raporty IDx ATC z Perun</strong> — kafelki MinIO zielone.',
              pulpit='FIDx-710_ATC, RAP_PERUN_IDx_ATC', stan='zielone'),
            D('D4.3', 'Kontrola pliku zwrotnego FIDx-928',
              'Wiersz <strong>ATC Based Validation (FIDx-928)</strong> — kolumna CCtool wysł. zielona '
              'w terminie TET. Rozwinięcie agregatu pokazuje pliki wejściowe walidacji (645, 710_ATC, 882).',
              pulpit='FIDx-928', stan='zielony w terminie TET'),
        ],
        fallbacki=[
            F('F4.1', 'Brak transferu paczki ATC do Perun4V', 'Kolumna sFTP/ZP wysł. agregatu ATC bez potwierdzenia > 30 min.',
              'Wykonaj scenariusz <strong>B1</strong> dla paczki <strong>PERUN_IDx_ATC</strong> — pobierz ZIP z CCM, '
              'wgraj do Perun4V, uruchom obliczenia, odeślij IVA_ATC i raporty przez CCM.', ref='#B1',
              kto='Dyspozytor PSE',
              termin='Do CET paczki PERUN_IDx_ATC.',
              kryterium='Obliczenie ATC widoczne w Perun4V, IVA_ATC wysłana.'),
            F('F4.2', 'Brakująca / za mała składowa paczki ATC', 'Kafelek składowej szary, czarny lub z „!".',
              'Postępuj jak w <strong>B2</strong> (za mały plik) lub <strong>B3</strong> (brak składowej) — '
              'pobranie z CCCt Message Viewer i wysyłka przez CCM.', ref='#B3',
              kto='Dyspozytor PSE',
              termin='Do CET paczki PERUN_IDx_ATC.',
              kryterium='Komplet składowych zielony, agregat ATC przeliczony.'),
            F('F4.3', 'Brak pliku FIDx-928 w terminie', 'Kafelek FIDx-928 pomarańczowy/czerwony po TET.',
              'Sprawdź MinIO <code>cca/ID_FBCC/out/[BD]</code>; jeśli pliku brak — <strong>poinformuj CCC '
              'telefonicznie</strong>. PSE nie ma lokalnego fallbacku dla walidacji ATC — brak wyniku w czasie '
              'oznacza brak dalszych czynności po stronie dyspozytora poza zgłoszeniem.', ref='#R07',
              kto='CCC (TSCNET / Coreso)',
              termin='Do CET pozycji FIDx-928.',
              kryterium='Plik FIDx-928 dostarczony przez CCC albo CCC potwierdza dalsze postępowanie.',
              eskalacja=ESK_CCC),
        ]),

    dict(
        id='F5', nazwa='Faza 5 — Allocation Constraints (AC)',
        obszar='IDCC(x) — Allocation Constraints',
        wstep='<p>PSE publikuje ograniczenia alokacyjne wyznaczone we własnym zakresie.</p><ul class="kv"><li><b>Ścieżka pliku:</b> ZP → Connector 2.0 → Core CC Tool → PuTo.</li><li><b>Znaczenie:</b> plik jest wynikiem procesu IDCC dla danej iteracji.</li></ul>',
        img=['screens/ac_zp/image1.png', 'screens/ac_zp/image2.png', 'screens/ccm/ccm-028.png',
             'screens/ccm/ccm-032.png'],
        podpisy={
            'screens/ac_zp/image1.png': 'IDCC(b): dokument AC FID2-831 w ZP, tabela NTC (EXP 800 / IMP 700)',
            'screens/ac_zp/image2.png': 'ZP: bilansowe ograniczenia alokacji (intraday), tabela ATC/AAC',
            'screens/ccm/ccm-028.png': 'IDCC(b): dymek FID2-831, ujemna wartość ograniczenia',
            'screens/ccm/ccm-032.png': 'IDCC(b): dymek FID2-831, szeregi czasowe niezgodne z regułami MTU',
        },
        czynnosci=[
            A('A5.1', 'Automatyczne wysyłki z aplikacji ZP', 'ZP (automat)',
              'ZP wysyła najbardziej aktualną wersję AC wg stałego wzorca: <strong>FID1</strong> — v1 o 13:45, '
              'v+1 o 14:20; <strong>FID2</strong> — v1 o 13:45 (D-1), v+1 o 21:40 (D-1); '
              '<strong>FID3C / FID3</strong> — v1 o 13:45 (D-1), v+1 o 04:10 oraz o 09:40 (D).',
              stan='plik AC wysłany z ZP'),
            A('A5.2', 'Transport i walidacja w CCCt', 'Connector 2.0 / Core CC Tool',
              'Connector przekazuje plik do CCCt; CCCt waliduje i odsyła ACK, a następnie publikuje AC do '
              '<strong>PuTo</strong>.',
              pulpit='AC FIDx-831 — <em>CCtool wysł.</em> + <em>CCtool zwalid.</em>', stan='2 × zielony'),
            D('D5.1', 'Kontrola wiersza AC',
              'Wiersz <strong>AC (FIDx-831)</strong> — oba kafelki zielone przed TET. Dymek kafelka pokazuje '
              'numer wersji pliku; sprawdź, czy opublikowana wersja jest najbardziej aktualną z ZP.',
              pulpit='AC FIDx-831', stan='2 × zielony'),
        ],
        fallbacki=[
            F('F5.1', 'Brak pliku AC / brak wersji w ZP', 'Kafelek AC pomarańczowy lub czerwony; w ZP brak aktualnej wersji.',
              'Procedura <strong>P02</strong>: otwórz aplikację ZP → zakładka <strong>bilans AC</strong> → wybierz '
              'pozycję FIDx-831 → <strong>Pobierz XML</strong>. Gdy wersji brak: wróć do okna „bilans AC" → wybierz '
              'wersję → <strong>Nowa wersja</strong> → po wygenerowaniu pobierz XML. Następnie wyślij plik: '
              'CCM → PPM → Wyślij (po CET: „Wyślij po CET") albo CCCt → Manual Upload (<strong>P01</strong>).',
              ref='#R20',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC (FIDx-831).',
              kryterium='Oba kafelki AC zielone albo status W po wysyłce ręcznej i zielony po ACK.'),
            F('F5.2', 'ACK kod 20 — bramka zamknięta',
              'Dymek: „Gate for provided message definition is not opened".',
              'Sprawdź, czy mieścisz się w oknie TET/CET dla danej iteracji. W CCCt zweryfikuj '
              '<code>IDx-AC-FORWARDING</code>; zgłoś do administratora CCCt i do zespołu zgłoszeń.', ref='#ack',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC.',
              kryterium='Ponowna wysyłka potwierdzona ACK 0 albo administrator CCCt potwierdza otwarcie '
              'bramki.',
              eskalacja=ESK_USY),
            F('F5.3', 'ACK kod 21 — wersja nie wyższa od zapisanej',
              'Dymek: „Provided version is not higher than already stored data".',
              'Wygeneruj w ZP <strong>nową wersję</strong> pliku (przycisk „Nowa wersja") i wyślij ponownie.',
              ref='#ack',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC.',
              kryterium='Nowa wersja pliku potwierdzona ACK 0.'),
            F('F5.4', 'Komunikat o nieprawidłowych szeregach czasowych',
              '„Message has some invalid timeSeries that does not meet primary MTU rules".',
              'Popraw strukturę pliku po stronie źródła (ZP) i wyślij ponownie. Jeżeli poprawa nie jest możliwa '
              'przed CET — zgłoś i poinformuj CCC.', ref='#ack',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC.',
              kryterium='Poprawiony plik potwierdzony ACK 0.'),
            F('F5.5', 'Komunikat o ujemnej wartości ograniczenia',
              '„Delivered constraint value is negative" (dymek kafelka FIDx-831).',
              'Komunikat <strong>nieaktualny</strong> — Core CC Tool akceptuje wartości ujemne. Zweryfikuj status '
              'w Message Viewer; jeżeli plik ma status Processed, nadaj w CCM status ręczny „R" i odnotuj zdarzenie.',
              ref='#ack',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC.',
              kryterium='Status Processed dla FIDx-831 w Message Viewer.'),
        ]),

    dict(
        id='F6', nazwa='Faza 6 — ID ATC Extraction i finalne NTC',
        obszar='IDCC(x) — Finalne wyniki NTC z procesu IDCC',
        wstep='<p>Faza centralna: CCCt wyznacza ATC/NTC na bazie najnowszych AAC i przekazuje wyniki do XBID.</p><ul class="kv"><li><b>Zakres PSE:</b> wartości dla granic 50Hertz–PSE, CEPS–PSE i SEPS–PLC.</li><li><b>Współodpowiedzialność:</b> TSO po obu stronach granicy sprawdzają poprawność wgranych zdolności i potwierdzają je do CCC.</li></ul>',
        czynnosci=[
            A('A6.1', 'Ekstrakcja ATC i wyznaczenie NTC', 'Core CC Tool / FBPCM',
              'Powstają <strong>Final Intraday NTC (FIDx-921)</strong> oraz wartości ATC (FIDx-922) per granica; '
              'wyniki przekazywane są do <strong>XBID</strong>. Kanałem zapasowym jest sFTP.',
              pulpit='Final Intraday NTC FIDx-921 — <em>sFTP/ZP wysł.</em>', stan='kafelek zielony'),
            A('A6.2', 'Produkty końcowe fazy centralnej', 'FBPCM',
              'Dodatkowo publikowane są: CGM at AAC, GLSK Nodal PTDFs (FIDx-935), AAC FB Domain (FIDx-936), '
              'raporty DQC i logi. PSE wyłącznie odbiera — brak czynności wykonawczych.',
              stan='produkty odebrane'),
            D('D6.1', 'Kontrola finalnych NTC',
              'Wiersz <strong>Final Intraday NTC (FIDx-921)</strong> — kolumna sFTP/ZP wysł. zielona w terminie. '
              'Terminy graniczne wysyłki do XBID: <strong>IDCC(b) 21:45</strong>, <strong>IDCC(c) 04:30</strong>, '
              '<strong>IDCC(d) 09:45</strong>.',
              pulpit='FIDx-921', stan='zielony w terminie'),
            D('D6.2', 'Weryfikacja zdolności na granicach PSE',
              'Przy ręcznej wysyłce NTC do XBID lub problemie z ACK — sprawdź poprawność zdolności wgranych '
              'na granicach PSE i <strong>potwierdź je do CCC</strong>. Odpowiedzialność jest wspólna dla TSO '
              'po obu stronach granicy.',
              stan='potwierdzenie przekazane do CCC'),
        ],
        fallbacki=[
            F('F6.1', 'NTC po terminie docelowym', 'Wyniki NTC publikowane po 21:45 (b) / 09:45 (d).',
              'PSE otrzymuje informację mailem; na rynek publikowany jest <strong>UMM</strong>. '
              'Bez czynności wykonawczych PSE — odnotuj w dokumentacji dyżuru.',
              kod='ID2_15 / ID3_15 (maile 24, 22 / 23, 22)',
              kto='CCC (TSCNET / Coreso)',
              termin='Nie dotyczy: brak czynności wykonawczych PSE.',
              kryterium='UMM opublikowany, wpis w karcie A.4.'),
            F('F6.2', 'Opóźnienie po IDA2 / IDA3', 'NTC po 21:55 (b) / 09:55 (d); restart procesu.',
              'PSE otrzymuje informację; publikowany jest UMM o opóźnieniu zdolności. Warunek brzegowy: '
              'NTC musi trafić do XBID przed 22:30 (b) / 10:30 (d).', kod='ID2_16 / ID3_16 (maile 32, 33)',
              kto='CCC (TSCNET / Coreso)',
              termin='Nie dotyczy: brak czynności wykonawczych PSE.',
              kryterium='UMM opublikowany, wpis w karcie A.4.'),
            F('F6.3', 'Nieudana ekstrakcja ATC', 'CCCt nie wyznaczył ATC dla doby.',
              'PSE otrzymuje informację mailem; publikowany jest UMM. Brak czynności wykonawczych PSE.',
              kod='ID2_17 / ID3C_15 / ID3_17',
              kto='CCC (TSCNET / Coreso)',
              termin='Nie dotyczy: brak czynności wykonawczych PSE.',
              kryterium='UMM opublikowany, wpis w karcie A.4.'),
            F('F6.4', 'Brak lub negatywny ACK dla NTC', 'XBID nie potwierdza przyjęcia FIDx-921.',
              'Współodpowiedzialność PSE: TSO po obu stronach granicy weryfikują poprawność zdolności w XBID '
              'i potwierdzają wynik do CCC.', kod='ID2_19 / ID3C_17 / ID3_19 (maile 12, 7)',
              kto='Dyspozytor PSE i TSO po drugiej stronie granicy',
              termin='Do zamknięcia iteracji.',
              kryterium='Zdolności na granicach PSE potwierdzone w XBID przez oba TSO.',
              eskalacja=ESK_CCC),
            F('F6.5', 'Core CC Tool niedostępny w CET dowolnego kroku', 'Awaria CCCt zgłoszona przez CCC.',
              'PSE otrzymuje informację mailem o awarii; publikowany jest UMM. Gdy proces zostaje oddany TSO — '
              'PSE dostarcza policzone AAC do XBID lokalnym narzędziem i potwierdza ich obecność do CCC.',
              kod='ID2_23 / ID3C_21 / ID3_23',
              kto='CCC (TSCNET / Coreso)',
              termin='Wg instrukcji CCC.',
              kryterium='UMM opublikowany; gdy proces zostaje oddany TSO, AAC dostarczone lokalnie i '
              'potwierdzone do CCC.',
              eskalacja=ESK_CCC),
        ]),

    dict(
        id='F7', nazwa='Faza 7 — Zamknięcie iteracji i dokumentacja',
        wstep='<p>Czynności kończące iterację. Wykonaj je po każdym działaniu ręcznym.</p>',
        czynnosci=[
            D('D7.1', 'Wpis w karcie A.4 (procedura P06)',
              'Każde działanie ręczne odnotuj w karcie A.4. Wpis zawiera:'
              '<ul>'
              '<li>datę i iterację,</li>'
              '<li>kod FIDx pliku,</li>'
              '<li>stan kafelka przed działaniem i po nim,</li>'
              '<li>zastosowaną procedurę i zidentyfikowane ryzyko,</li>'
              '<li>wersję pliku, treść zgłoszenia i uwagi.</li>'
              '</ul>',
              stan='wpis wykonany'),
            D('D7.2', 'Zgłoszenie ryzyk',
              '⚠ <strong>Każde ryzyko zgłoś do: CIZ, WPO, PSE-I (PSE Innowacje).</strong> Adresat zależy od '
              'obszaru awarii:'
              '<ul>'
              '<li>narzędzia PSE (CCM, Connector 2.0, MinIO, sFTP): PSE Innowacje,</li>'
              '<li>CCA i IVA BACKUP: zespół utrzymania CCA,</li>'
              '<li>ZP: zespół utrzymania ZP,</li>'
              '<li>proces centralny: telefonicznie do CCC/RCC.</li>'
              '</ul>',
              stan='zgłoszenie zarejestrowane'),
            D('D7.3', 'Przekazanie zmiany dyżuru',
              'Przekaż następnej zmianie: stan iteracji, otwarte zgłoszenia, pliki wysłane ręcznie oraz pozycje '
              'ze statusem ręcznym „R" (wymagają weryfikacji po napłynięciu ACK).',
              stan='zmiana przekazana'),
        ],
        fallbacki=[]),
]

FAZY_A = [
    dict(
        id='A1', nazwa='Faza A1 — Distribution of Initial Data',
        wstep='<p>CCC wysyła do XBID pliki high-negative NTC jako test komunikacji.</p><ul class="kv"><li><b>Wykonuje:</b> CCC.</li><li><b>Rola PSE:</b> monitoruj wynik na granicach PSE.</li></ul>',
        czynnosci=[
            A('Aa1.1', 'Dystrybucja high-negative NTC', 'CCC / Core CC Tool',
              'CCC przesyła do XBID pliki high-negative NTC (FID1-921) jako test komunikacji przed właściwym procesem.',
              stan='pliki przyjęte przez XBID'),
            D('Da1.1', 'Monitoring granic PSE',
              'Sprawdź, czy zdolności na granicach PSE zostały poprawnie przekazane. Brak lub negatywny ACK '
              'jest obsługiwany po stronie CCC.', stan='granice PSE potwierdzone'),
        ],
        fallbacki=[
            F('Fa1.1', 'Brak / negatywny ACK dla high-negative NTC', 'XBID nie potwierdza przyjęcia FID1-921.',
              'Działania po stronie CCC (ponowienie wysyłki przez sFTP i oczekiwanie na ACK). '
              'PSE monitoruje wynik na swoich granicach.', kod='ID1_1 (mail #1)',
              kto='CCC (TSCNET / Coreso)',
              termin='Do zamknięcia iteracji IDCC(a).',
              kryterium='ACK pozytywny dla FID1-921 albo CCC potwierdza publikację zdolności.',
              eskalacja=ESK_CCC),
        ]),
    dict(
        id='A2', nazwa='Faza A2 — Open gates for AC (Allocation Constraints)',
        obszar='IDCC(a) — Allocation Constraints',
        wstep='<p>PSE dostarcza plik AC, czyli ograniczenia alokacyjne wyznaczone przez PSE (<code>FID1-831</code>).</p><ul class="kv"><li><b>Ścieżka pliku:</b> ZP → Connector 2.0 → Core CC Tool → PuTo.</li><li><b>Bramki:</b> TET 13:50, CET 14:45.</li></ul>',
        img=['screens/ccm/ccm-056.png', 'screens/ccm/ccm-027.png', 'screens/ccm/ccm-029.png',
             'screens/ccm/ccm-031.png'],
        czynnosci=[
            A('Aa2.1', 'Automatyczne wysyłki z ZP', 'ZP (automat)',
              'ZP wysyła najbardziej aktualną wersję: <strong>v1 o 13:45</strong>, <strong>v+1 o 14:20</strong> '
              '(doba D-1).', stan='plik wysłany'),
            A('Aa2.2', 'Walidacja w CCCt i publikacja do PuTo', 'Connector 2.0 / Core CC Tool',
              'CCCt waliduje plik (ACK) i publikuje AC do PuTo jako wynik procesu IDCC(a).',
              pulpit='AC FID1-831 — <em>CCtool wysł.</em> + <em>CCtool zwalid.</em>', stan='2 × zielony'),
            D('Da2.1', 'Kontrola wiersza AC', 'Wiersz <strong>AC (FID1-831)</strong> — oba kafelki zielone przed TET 13:50.',
              pulpit='AC FID1-831', stan='2 × zielony'),
        ],
        fallbacki=[
            F('Fa2.1', 'Brak pliku AC / brak wersji w ZP', 'Kafelek pomarańczowy lub czerwony przed TET.',
              'Procedura <strong>P02</strong>: ZP → bilans AC → FID1-831 → Pobierz XML (gdy brak wersji: '
              '„Nowa wersja") → wysyłka przez CCM (PPM → Wyślij / Wyślij po CET) lub CCCt Manual Upload.',
              ref='#R20',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC (FID1-831, 14:45).',
              kryterium='Oba kafelki AC zielone.'),
            F('Fa2.2', 'ACK negatywny', 'Kody 20 / 21 / 30 lub komunikat MTU.',
              'Postępuj wg tabeli kodów ACK: bramka zamknięta → sprawdź okno i zgłoś; wersja duplikowana → '
              'wygeneruj nową wersję; rozmiar / MTU → popraw plik u źródła.', ref='#ack',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji AC (14:45).',
              kryterium='ACK pozytywny albo status ręczny R po potwierdzeniu pliku w CCCt.',
              eskalacja=ESK_USY),
        ]),
    dict(
        id='A3', nazwa='Faza A3 — Individual CB and ATC validation',
        obszar='IDCC(a) — ATC Based Validation',
        wstep='<p>PSE prowadzi walidację indywidualną: sprawdza, czy zdolności nie naruszają granic bezpieczeństwa w obszarze PSE i czy środki zaradcze temu zapobiegną.</p><ul class="kv"><li><b>Okno walidacji:</b> 40 min, zawsze co najmniej 25 min, także w fallbacku.</li><li><b>Zakres w IDCC(a):</b> brak paczki Perun i pliku IVA FBA; monitoruj wyłącznie plik zwrotny <code>FID1-928</code>.</li></ul>',
        czynnosci=[
            A('Aa3.1', 'Publikacja wersji v1 pliku FID1-928', 'CCA / Core CC Tool',
              'Około <strong>10:00 D-1</strong> publikowana jest wersja <strong>v1</strong> z wartościami zerowymi '
              '(fallback).', pulpit='ATC Based Validation FID1-928', stan='v1 dostępna'),
            A('Aa3.2', 'Walidacja CNEC-ów PL po SDAC i publikacja v2', 'CCA',
              'Po SDAC narzędzie CCA sprawdza CNEC-e PL i publikuje wersję <strong>v2</strong> z właściwym wynikiem '
              'walidacji ATC. TET <strong>13:40</strong>, CET <strong>14:20</strong>.',
              pulpit='FID1-928 — <em>CCtool wysł.</em> + <em>CCtool zwalid.</em>', stan='v2 zielona po 13:15 D-1'),
            D('Da3.1', 'Kontrola wersji v2',
              'Po <strong>13:15 D-1</strong> wiersz „ATC Based Validation (FID1-928)" pokazuje '
              '<strong>wersję 2</strong> i zielone kafelki. Wersja 1 zawiera wartości zerowe.',
              pulpit='FID1-928', stan='v2, kafelki zielone'),
            D('Da3.2', 'Aktualizacja EC/ATC dla wirtualnych hubów',
              'PSE może aktualizować EC/ATC (MD609) dla wirtualnych hubów do końca okna walidacji.',
              stan='aktualizacja wykonana, jeżeli wymagana'),
        ],
        fallbacki=[
            F('Fa3.1', 'Brak wersji v2 po 14:30 D-1', 'Na pulpicie nadal v1 lub kafelek nie jest zielony.',
              'Sprawdź MinIO <code>cca/ID_FBCC/out/[BD]</code>. Jeżeli pliku brak — <strong>poinformuj CCC '
              'telefonicznie</strong> o opóźnieniu i zgłoś. PSE nie ma lokalnego fallbacku walidacji ATC.',
              ref='#R07',
              kto='Dyspozytor PSE',
              termin='Do 14:30 D-1; po tej godzinie telefon do CCC.',
              kryterium='Plik FID1-928 w wersji v2 zielony na pulpicie.',
              eskalacja=ESK_CCC),
            F('Fa3.2', 'Opóźnione okno walidacji', 'Okno walidacji rozpoczyna się z opóźnieniem.',
              'PSE prowadzi walidację przez co najmniej <strong>25 min</strong> mimo opóźnienia; okno jest '
              'pauzowane i wznawiane przez CCC.', kod='ID1_16',
              kto='Dyspozytor PSE',
              termin='Okno walidacji trwa co najmniej 25 minut, także przy opóźnieniu.',
              kryterium='Walidacja zakończona, wynik przekazany do CCC.',
              eskalacja=ESK_CCC),
        ]),
    dict(
        id='A4', nazwa='Faza A4 — Final ID ATC extraction',
        obszar='IDCC(a) — Finalne wyniki NTC',
        wstep='<p>CCCt otwiera bramki, w których PSE dostarcza indywidualne EC/ATC.</p><ul class="kv"><li><b>Wynik finalny:</b> Final Intraday NTC (<code>FID1-921</code>) i wartości per granica (<code>ID1-921-XX</code>), wysyłane do XBID.</li><li><b>Bramki:</b> TET 14:45, CET 14:55.</li><li><b>Kanał zapasowy:</b> sFTP.</li></ul>',
        img=['screens/ccm/ccm-030.png'],
        czynnosci=[
            A('Aa4.1', 'Wyznaczenie i dystrybucja finalnych NTC', 'Core CC Tool',
              'CCCt publikuje FID1-921 oraz wartości per granica i przekazuje je do XBID.',
              pulpit='Final Intraday NTC FID1-921 — <em>sFTP/ZP wysł.</em>', stan='kafelek zielony'),
            D('Da4.1', 'Kontrola i potwierdzenie zdolności na granicach',
              'Sprawdź wiersz FID1-921 (sFTP/ZP wysł. zielony). TSO po obu stronach granicy — w tym PSE — '
              'współodpowiadają za sprawdzenie poprawności zdolności wgranych na swojej granicy '
              'i potwierdzenie ich do CCC.', pulpit='FID1-921', stan='zielony + potwierdzenie do CCC'),
        ],
        fallbacki=[
            F('Fa4.1', 'Brak / negatywny ACK dla NTC na granicy', 'XBID nie potwierdza przyjęcia FID1-921.',
              'PSE jako TSO na granicy współsprawdza poprawność NTC na swojej granicy i potwierdza wynik do CCC.',
              kod='ID1_23 (maile 12, 7)',
              kto='Dyspozytor PSE i TSO po drugiej stronie granicy',
              termin='Do zamknięcia iteracji.',
              kryterium='Zdolności na granicy potwierdzone przez oba TSO i przekazane do CCC.',
              eskalacja=ESK_CCC),
            F('Fa4.2', 'Błąd obliczeń AAC — przejęcie procesu przez TSO',
              'CCC wzywa TSO do przejęcia procesu IDCC(a).',
              'PSE dostarcza policzone AAC do XBID lokalnym narzędziem i potwierdza ich obecność do CCC.',
              kod='ID1_8 (mail #2), ID1_9, ID1_12',
              kto='Dyspozytor PSE',
              termin='Do terminu AAC danej iteracji: 20:00 dla IDCC(b), 02:00 dla IDCC(c), 07:00 dla '
              'IDCC(d).',
              kryterium='AAC widoczne w XBID i potwierdzone do CCC.',
              eskalacja=ESK_CCC),
            F('Fa4.3', 'ID CCCt down — proces oddany TSO', 'Awaria CCCt uniemożliwia prowadzenie procesu centralnie.',
              'PSE dostarcza policzone AAC do XBID lokalnym narzędziem <strong>najpóźniej do 20:00</strong> '
              '(warunek startu IDCC(b)) i potwierdza ich obecność do CCC.', kod='ID1_26',
              kto='Dyspozytor PSE',
              termin='Najpóźniej 20:00, to warunek startu IDCC(b).',
              kryterium='AAC dostarczone lokalnym narzędziem i potwierdzone do CCC.',
              eskalacja=ESK_CCC),
            F('Fa4.4', 'Problem EDX/ECP między PSE a CCCt', 'Pliki nie przechodzą między PSE a CCCt.',
              'PSE informuje USY/CCC i ręcznie wgrywa wejścia przez Message Viewer lub przesyła pliki mailem do CCC.',
              kod='ID1_27',
              kto='Dyspozytor PSE',
              termin='Przed najbliższą bramką CET.',
              kryterium='Pliki widoczne w CCCt Message Viewer albo potwierdzenie odbioru mailem od CCC.',
              eskalacja=ESK_USY),
        ]),
    dict(
        id='A5', nazwa='Faza A5 — MCR Data Gathering / Shadow Auction (MD250)',
        obszar='IDCC(a) — Shadow Auction',
        wstep='<p>Krok warunkowy, uruchamiany przy (częściowym) decouplingu SDAC na granicach Core.</p><ul class="kv"><li><b>Sygnał:</b> mailowe przypomnienie o obowiązku dostarczenia MD250.</li><li><b>Plik i kanał:</b> Shadow Auction Results (<code>FID1-250</code>) przez ECP/EDX.</li></ul>',
        img=['screens/ccm/ccm-051.png', 'screens/ccm/ccm-026.png', 'screens/ccm/ccm-121.png'],
        czynnosci=[
            A('Aa5.1', 'Wezwanie do dostarczenia MD250', 'CCC',
              'Przy decouplingu SDAC CCC wysyła wezwanie (mail #20). Terminy wg BPD: deadline 1 — 15:43, '
              'deadline 2 (przypomnienie) — 17:24. Na pulpicie dyspozytorskim wiersz MD250 ma '
              'TET <strong>17:24</strong> i CET <strong>17:58</strong>.', stan='wezwanie odebrane'),
            D('Da5.1', 'Dostarczenie MD250',
              'Prześlij wyniki Shadow Auction przez ECP/EDX do CCCt. Kontrola na pulpicie: wiersz '
              '<strong>MD250 (FID1-250)</strong> — kafelki CCtool wysł. i CCtool zwalid.',
              pulpit='MD250 FID1-250', stan='2 × zielony'),
            D('Da5.2', 'Wprowadzenie brakujących DA AAC do XBID',
              'Po <strong>17:24</strong> PSE wprowadza brakujące DA AAC bezpośrednio w XBID.',
              stan='AAC wprowadzone w XBID'),
        ],
        fallbacki=[
            F('Fa5.1', 'Decoupling SDAC — wymagane Shadow Auction', 'Częściowy lub pełny decoupling na granicach Core.',
              'PSE dostarcza MD250 do CCCt w wyznaczonych terminach; po 17:24 wprowadza brakujące DA AAC '
              'bezpośrednio w XBID.', kod='ID1_7 (mail #20)', ref='#R27',
              kto='Dyspozytor PSE',
              termin='MD250 w wyznaczonych terminach, do 17:24; brakujące DA AAC po 17:24.',
              kryterium='MD250 przyjęte przez CCCt (kafelek zielony lub W), AAC uzupełnione.',
              eskalacja=ESK_CCC),
            F('Fa5.2', 'Brak możliwości wysyłki MD250 automatycznie', 'ECP/EDX nie przyjmuje pliku.',
              'Wyślij plik ręcznie z CCM: <strong>PPM → Wyślij</strong> (po CET: „Wyślij po CET") albo przez '
              'CCCt Manual Upload. Odnotuj i zgłoś.', ref='#c9',
              kto='Dyspozytor PSE',
              termin='Do CET pozycji MD250 (FID1-250).',
              kryterium='Kafelek MD250 ze statusem W, po ACK zielony.'),
        ]),
    dict(
        id='A6', nazwa='Faza A6 — Changing individual factors (rLTAincl / rAmrId)',
        wstep='<p>Krok wewnętrzny PSE: zmiana parametrów redukcji wirtualnych zdolności.</p><ul class="kv"><li><b>Kiedy:</b> poza bieżącym dyżurem, według harmonogramu.</li></ul>',
        czynnosci=[
            D('Da6.1', 'Harmonogram zmiany parametrów',
              '<strong>D-14</strong> — poinformuj pozostałych TSO przez Core CCB; <strong>D-7</strong> — '
              'opublikuj Market Message do interesariuszy zewnętrznych i NRA; <strong>D</strong> — wprowadź '
              'zmianę w ekstrakcji ATC na poziomie obszaru i granicy (rLTA).', stan='zmiana wdrożona'),
        ],
        fallbacki=[]),
]


def faza_times(f):
    """Bramki TET/CET pozycji z obszaru danej fazy, w rozbiciu na iteracje.

    Treść czynności jest wspólna dla IDCC(b)–(e); różnicują je wyłącznie godziny,
    dlatego każda faza otwiera się własną tabelą czasów."""
    obszar = f.get('obszar')
    if not obszar:
        return ''
    spec = PULPIT_A if obszar.startswith('IDCC(a)') else PULPIT
    baza = obszar.split(' (')[0]                  # „… Individual Validation (składowe agregatu)"
    items = [it for area, its in spec if area.split(' (')[0] == baza for it in its]
    if not items:
        return ''
    single = spec is PULPIT_A
    skladowe = 'składow' in obszar                # faza opisuje składowe, nie nagłówki agregatów
    iters = ['IDCC(a)'] if single else ITERS
    rows, seen = [], set()
    for lvl, name, code, chans in items:
        if (lvl == 1) != skladowe or (code, name) in seen:
            continue
        seen.add((code, name))
        # TIMES kluczowane kodem uniwersalnym, także dla pozycji IDCC(a)
        ucode = 'FIDx-710_BACKUP' if name == 'IVA Backup' else univ(code)
        t = times_row(ucode, name) or times_row(ucode) or times_row(univ(code), name)
        cells = []
        for it in iters:
            v = t.get(it)
            cells.append(f'<td>{esc(v[0])} / {esc(v[1])}</td>' if v else '<td class="na">—</td>')
        rows.append(f'<tr><td class="flow">{esc(name)}</td><td class="code">{esc(code)}</td>'
                    f'{"".join(cells)}</tr>')
    if not rows:
        return ''
    hdr = ('<th>IDCC(a)</th>' if single else
           '<th>IDCC(b) FID2</th><th>IDCC(c) FID3C</th><th>IDCC(d) / (e) FID3</th>')
    stopka = '' if single else ('<p class="note">IDCC(e) prowadź według kolumny IDCC(d); warianty '
                                'czasowe A/B nie zmieniają kolejności czynności.</p>')
    return ('<div class="fazatimes"><h4>Bramki czasowe w tej fazie (TET / CET)</h4>'
            f'<table class="ref times"><thead><tr><th>Nazwa przepływu</th><th>Kod</th>{hdr}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>{stopka}</div>')


def fb_pola(fb):
    """Termin, kryterium zamknięcia i eskalacja pod opisem działania fallbackowego."""
    poz = [('Termin', esc(fb.get('termin', ''))),
           ('Kryterium zamknięcia', esc(fb.get('kryterium', ''))),
           ('Eskalacja', fb.get('eskalacja', '') or ESK_ZGLOSZENIE)]
    lis = ''.join(f'<li><b>{lab}:</b> {tresc}</li>' for lab, tresc in poz if tresc)
    return f'<ul class="fbpola">{lis}</ul>' if lis else ''


def render_faza(f):
    parts = [f'<h3 id="{f["id"]}">{esc(f["nazwa"])}</h3>']
    if f.get('obszar'):
        parts.append(f'<p class="areatag">Obszar pulpitu: <strong>{esc(f["obszar"])}</strong></p>')
    if f.get('wstep'):
        parts.append(f'<div class="lead">{f["wstep"]}</div>')
    parts.append(faza_times(f))
    if f.get('img'):
        parts.append(shots(f['img'], f.get('podpisy')))
    for g in f.get('gal', []):
        parts.append(gallery(*g))

    auto = [c for c in f['czynnosci'] if c['typ'] == 'A']
    dysp = [c for c in f['czynnosci'] if c['typ'] == 'D']

    def block(items, title, cls):
        if not items:
            return ''
        rows = []
        for c in items:
            extra = []
            if c.get('pulpit'):
                extra.append(f'<span class="mini"><b>Pulpit:</b> {c["pulpit"]}</span>')
            if c.get('stan'):
                extra.append(f'<span class="mini ok"><b>Stan docelowy:</b> {esc(c["stan"])}</span>')
            if c.get('ref'):
                extra.append(f'<a class="mini lnk" href="{c["ref"]}">szczegóły czynności ręcznej ▸</a>')
            rows.append(
                f'<tr><td class="cid">{esc(c["id"])}</td><td class="ctit"><strong>{esc(c["tytul"])}</strong>'
                f'<div class="who">{esc(c["kto"])}</div></td>'
                f'<td class="cdesc">{c["opis"]}{("<div class=extras>" + " ".join(extra) + "</div>") if extra else ""}'
                f'{refshot(c.get("ref", "")) or auto_refshot(c["opis"])}</td></tr>')
        return (f'<div class="cblock {cls}"><h4>{title}</h4><table class="acts">'
                f'<tbody>{"".join(rows)}</tbody></table></div>')

    parts.append(block(auto, '⚙ Czynności automatyczne (bez udziału dyspozytora)', 'auto'))
    parts.append(block(dysp, '👁 Czynności dyspozytora (kontrola i decyzje)', 'dysp'))

    if f.get('fallbacki'):
        rows = []
        for fb in f['fallbacki']:
            kod = f'<div class="fkod">{esc(fb["kod"])}</div>' if fb.get('kod') else ''
            ref = f' <a class="mini lnk" href="{fb["ref"]}">więcej ▸</a>' if fb.get('ref') else ''
            rows.append(f'<tr id="fb-{esc(fb["id"])}"><td class="cid">{esc(fb["id"])}</td>'
                        f'<td class="ctit"><strong>{esc(fb["tytul"])}</strong>'
                        f'<div class="warun">{esc(fb["warunek"])}</div>'
                        f'<div class="who">{esc(fb.get("kto", ""))}</div>{kod}</td>'
                        f'<td class="cdesc">{fb["dzialanie"]}{ref}{fb_pola(fb)}'
                        f'{refshot(fb.get("ref", "")) or auto_refshot(fb["dzialanie"])}</td></tr>')
        parts.append('<div class="cblock fall"><h4>⚠ Czynności fallbackowe / awaryjne</h4>'
                     f'<table class="acts"><tbody>{"".join(rows)}</tbody></table></div>')
    return '\n'.join(parts)


# ══════════════════════════════════════════════════════════════════════════
# 4. CZYNNOŚCI RĘCZNE W CCM (z ekranami)
# ══════════════════════════════════════════════════════════════════════════
CCM_ACTIONS = [
    dict(id='c1', tytul='C.1 — Logowanie i wybór pulpitu dyspozytorskiego',
         kroki=[
             'Otwórz przeglądarkę i przejdź pod adres <code>https://ccm.spsm.pse.pl</code>. '
             'Na stanowisku dyspozytorskim logowanie jest zautomatyzowane.',
             'Na liście pulpitów wybierz właściwą pozycję i kliknij ikonę <strong>oka 👁</strong>.',
             'Dla procesu śróddziennego użyj pulpitu <strong>„IDCC FB Pulpit dyspozytorski"</strong>; '
             'pulpit <strong>„IDCC (do 3C) z ATC i SFTP"</strong> zawiera dodatkowo tor ATC i kolumnę sFTP.',
         ],
         img=['screens/ccm/ccm-000.png', 'screens/ccm/ccm-001.png', 'screens/ccm/ccm-003.png',
              'screens/ccm/ccm-004.png'],
         ikony=['screens/ccm/ccm-002.png']),
    dict(id='c2', tytul='C.2 — Wybór doby handlowej (Business Day)',
         kroki=[
             'Doba handlowa widoczna jest w nagłówku pulpitu w polu <strong>Business Day</strong>.',
             'Zmiana o jeden dzień — <strong>strzałki ◀ ▶</strong> po bokach pola.',
             'Skok do dowolnej daty — ikona <strong>kalendarza 📅</strong> i wybór dnia.',
             '⚠ Przed każdą czynnością upewnij się, że pracujesz na właściwej dobie — pulpit nie ostrzega '
             'przed pracą na niewłaściwym BD.',
         ],
         img=['screens/ccm/ccm-005.png', 'screens/ccm/ccm-011.png'],
         ikony=['screens/ccm/ccm-006.png', 'screens/ccm/ccm-007.png', 'screens/ccm/ccm-008.png',
                'screens/ccm/ccm-009.png', 'screens/ccm/ccm-010.png']),
    dict(id='c3', tytul='C.3 — Tryby odświeżania pulpitu',
         kroki=[
             'Dostępne tryby: <strong>ultraszybki (10 s)</strong>, <strong>szybki (30 s)</strong>, '
             '<strong>wolny (5 min — domyślny)</strong>.',
             'Licznik obok przycisku pokazuje czas do najbliższego automatycznego odświeżenia.',
             'Zalecenie: tryb <strong>szybki</strong> przez cały dyżur, <strong>ultraszybki</strong> w oknie '
             'walidacji i przy każdej czynności ręcznej.',
             'Odświeżenie natychmiastowe — przycisk ręcznego odświeżenia.',
         ],
         img=['screens/ccm/ccm-012.png', 'screens/ccm/ccm-106.png'],
         ikony=['screens/ccm/ccm-013.png', 'screens/ccm/ccm-014.png']),
    dict(id='c4', tytul='C.4 — Powiadomienia przeglądarki',
         kroki=[
             'Pulpit sygnalizuje ostrzeżeniem w nagłówku, gdy powiadomienia są wyłączone.',
             'Kliknij ikonę kłódki przy adresie → ustaw <strong>Powiadomienia: Dozwolone</strong> → odśwież stronę.',
             'Sprawdź działanie przyciskiem <strong>Test powiadomień</strong>; pojawia się komunikat '
             '„powiadomienia poprawnie skonfigurowane".',
             'Przykład powiadomienia roboczego: „konieczna weryfikacja statusu FIDx-710 (IVA)".',
         ],
         img=['screens/ccm/ccm-073.png', 'screens/ccm/ccm-076.png', 'screens/ccm/ccm-075.png',
              'screens/ccm/ccm-078.png', 'screens/ccm/ccm-081.png', 'screens/ccm/ccm-082.png',
              'screens/ccm/ccm-072.png', 'screens/ccm/ccm-079.png'],
         ikony=['screens/ccm/ccm-074.png', 'screens/ccm/ccm-077.png', 'screens/ccm/ccm-080.png']),
    dict(id='c5', tytul='C.5 — Legenda kolorów i odczyt kafelków',
         kroki=[
             'Przycisk <strong>Legenda</strong> w nagłówku rozwija pełny opis znaczenia kolorów i oznaczeń.',
             'Kolor kafelka odpowiada stanowi dokumentu w danym kanale (kolumnie); oznaczenia literowe '
             '(<strong>R</strong>, <strong>W</strong>) i symbole (<strong>!</strong>, <strong>?</strong>) '
             'doprecyzowują stan.',
             'Pełna macierz stanów per plik znajduje się w rozdziale '
             '<a href="#stany">Katalog stanów kafelków</a>.',
         ],
         img=['screens/ccm/ccm-017.png', 'screens/ccm/ccm-137.png'],
         ikony=['screens/ccm/ccm-016.png', 'screens/ccm/ccm-018.png', 'screens/ccm/ccm-019.png',
                'screens/ccm/ccm-021.png', 'screens/ccm/ccm-025.png', 'screens/ccm/ccm-035.png',
                'screens/ccm/ccm-036.png', 'screens/ccm/ccm-038.png', 'screens/ccm/ccm-040.png',
                'screens/ccm/ccm-042.png', 'screens/ccm/ccm-044.png', 'screens/ccm/ccm-046.png']),
    dict(id='c6', tytul='C.6 — Dymki kafelków i okno „Informacje"',
         kroki=[
             'Najedź kursorem na kafelek — dymek pokazuje nazwę pliku, wersję i treść komunikatu ACK.',
             'Kliknij LPM na kafelek statusu → <strong>Informacje</strong>: rozmiar rzeczywisty i wymagany, '
             'lokalizacja MinIO, data dostarczenia.',
             'Typowe komunikaty: „Message fully accepted" (OK), „Gate ... is not opened" (kod 20), '
             '„Provided version is not higher..." (kod 21), „file size mismatch" (kod 30), '
             '„invalid timeSeries ... MTU rules", „Błąd procesu", „Dokument niedostarczony (D-1)".',
         ],
         img=['screens/ccm/ccm-033.png', 'screens/ccm/ccm-023.png', 'screens/ccm/ccm-024.png',
              'screens/ccm/ccm-020.png', 'screens/ccm/ccm-022.png', 'screens/ccm/ccm-026.png',
              'screens/ccm/ccm-029.png', 'screens/ccm/ccm-031.png', 'screens/ccm/ccm-039.png',
              'screens/ccm/ccm-041.png', 'screens/ccm/ccm-045.png', 'screens/ccm/ccm-091.png',
              'screens/ccm/ccm-092.png', 'screens/ccm/ccm-093.png', 'screens/ccm/ccm-094.png',
              'screens/ccm/ccm-043.png', 'screens/ccm/ccm-139.png', 'screens/ccm/ccm-140.png',
              'screens/ccm/ccm-141.png', 'screens/ccm/ccm-027.png', 'screens/ccm/ccm-028.png',
              'screens/ccm/ccm-030.png', 'screens/ccm/ccm-032.png']),
    dict(id='c7', tytul='C.7 — Rozwijanie agregatów (paczki ZIP i pliki złożone)',
         kroki=[
             'Wiersze agregatów (<strong>Paczka ZIP IDx do Perun</strong>, <strong>Paczka ZIP IDx_ATC</strong>, '
             '<strong>IVA Backup</strong>, <strong>ATC Based Validation</strong>, '
             '<strong>Vertices ... file ATC</strong>) mają strzałkę rozwijania.',
             'Kolor nagłówka agregatu odzwierciedla <strong>najgorszy</strong> stan spośród składowych — '
             'zawsze rozwiń grupę, aby wskazać plik będący źródłem problemu.',
             'Po ręcznym uzupełnieniu składowych nagłówek agregatu przyjmuje status „W" (wysłany ręcznie), '
             'a Connector buduje paczkę ponownie.',
         ],
         img=['screens/ccm/ccm-102.png', 'screens/ccm/ccm-104.png', 'screens/ccm/ccm-068.png',
              'screens/ccm/ccm-066.png', 'screens/ccm/ccm-067.png', 'screens/ccm/ccm-069.png',
              'screens/ccm/ccm-070.png', 'screens/ccm/ccm-071.png'],
         ikony=['screens/ccm/ccm-095.png', 'screens/ccm/ccm-096.png', 'screens/ccm/ccm-099.png',
                'screens/ccm/ccm-100.png', 'screens/ccm/ccm-101.png']),
    dict(id='c8', tytul='C.8 — Pobranie pliku z pulpitu',
         kroki=[
             'PPM na wierszu pliku → <strong>Pobierz</strong>. Dla agregatu dostępna jest opcja pobrania '
             'całej paczki ZIP.',
             'Plik trafia do katalogu pobierania przeglądarki — upewnij się, że przeglądarka pyta o lokalizację '
             '(ustawienia pobierania Chrome/Firefox), aby zapisać plik w katalogu roboczym dyżuru.',
             'Postęp pobierania większych plików (np. CGM ~8,7 MB) widoczny jest w pasku przeglądarki.',
         ],
         img=['screens/ccm/ccm-131.png', 'screens/ccm/ccm-132.png', 'screens/ccm/ccm-133.png',
              'screens/ccm/ccm-134.png', 'screens/ccm/ccm-135.png', 'screens/ccm/ccm-136.png']),
    dict(id='c9', tytul='C.9 — Ręczna wysyłka pliku przed CET',
         kroki=[
             'PPM na wierszu pliku → <strong>Wyślij</strong>.',
             'W oknie wysyłki wskaż plik z dysku (przycisk wyboru pliku → okno systemowe „Otwórz").',
             'Zatwierdź przyciskiem <strong>Wyślij</strong> — pasek pokazuje postęp wysyłki.',
             'Po zakończeniu wiersz pokazuje numer wersji i status <strong>ciemnozielony „W"</strong>; '
             'po napłynięciu ACK kolumna walidacji zmienia się na zieloną.',
             '⚠ Kontrola nazwy pliku: błąd <strong>kod 39</strong> — nieprawidłowa nazwa FID; '
             '<strong>kod 40</strong> — nieprawidłowa data w nazwie.',
         ],
         img=['screens/ccm/ccm-109.png', 'screens/ccm/ccm-110.png', 'screens/ccm/ccm-111.png',
              'screens/ccm/ccm-112.png', 'screens/ccm/ccm-113.png', 'screens/ccm/ccm-115.png',
              'screens/ccm/ccm-116.png', 'screens/ccm/ccm-118.png', 'screens/ccm/ccm-122.png',
              'screens/ccm/ccm-123.png', 'screens/ccm/ccm-124.png'],
         ikony=['screens/ccm/ccm-114.png']),
    dict(id='c10', tytul='C.10 — Wysyłka po CET',
         kroki=[
             'Po przekroczeniu Critical End Time standardowa opcja „Wyślij" jest zastąpiona przez '
             '<strong>Wyślij po CET</strong>.',
             'Przebieg jest identyczny jak przy wysyłce zwykłej; status wynikowy to '
             '<strong>„W po CET"</strong>, a walidacja — jeśli napłynie — status <strong>fioletowy</strong>.',
             'Wysyłkę po CET zawsze odnotuj w karcie A.4 (procedura P06) i zgłoś przyczynę opóźnienia.',
         ],
         img=['screens/ccm/ccm-120.png', 'screens/ccm/ccm-121.png'],
         ikony=['screens/ccm/ccm-119.png']),
    dict(id='c11', tytul='C.11 — Status ręczny „R" i przywrócenie statusu',
         kroki=[
             'PPM na wierszu → <strong>Ustaw status ręcznie</strong>. Dostępne warianty: '
             '<strong>Nowa wersja</strong> (rejestracja pliku dostarczonego poza CCM) oraz '
             '<strong>Tylko zmiana statusu</strong>.',
             'Podaj kanał dostarczenia (EDX / KAFKA / CCCTOOL / MINIO / PERUN) i opis — trafiają do dymka kafelka.',
             'Status ręczny stosuj wyłącznie po <strong>potwierdzeniu w narzędziu docelowym</strong> '
             '(np. status <em>Processed</em> w CCCt Message Viewer), nigdy „na zapas".',
             'Cofnięcie: PPM → <strong>Przywróć status</strong> → potwierdzenie. Pulpit wraca do stanu '
             'automatycznego.',
             'Każde nadanie i cofnięcie statusu odnotuj w karcie A.4.',
         ],
         img=['screens/ccm/ccm-057.png', 'screens/ccm/ccm-058.png', 'screens/ccm/ccm-061.png',
              'screens/ccm/ccm-060.png', 'screens/ccm/ccm-059.png', 'screens/ccm/ccm-063.png',
              'screens/ccm/ccm-064.png', 'screens/ccm/ccm-065.png', 'screens/ccm/ccm-051.png',
              'screens/ccm/ccm-138.png'],
         ikony=['screens/ccm/ccm-105.png', 'screens/ccm/ccm-108.png']),
    dict(id='c12', tytul='C.12 — Wysyłka IVA BACKUP do CCTool',
         kroki=[
             'Warunek: wynik Perun4V jest niekompletny (ERR-I) lub brak wyniku (Process failed), '
             'a wiersz <strong>IVA Backup</strong> ma zielony kafelek MinIO.',
             '<strong>v1</strong> = backup na wszystkie timestampy — wysyłaj wyłącznie przy <em>Process failed</em>. '
             '<strong>v2+</strong> = wyniki Perun uzupełnione backupem — wysyłaj przy <em>ERR-I</em>.',
             'PPM na wierszu IVA Backup → <strong>Wyślij do CCTool</strong> → wpisz opis (np. „Process failed – v1" '
             'lub lista niepoliczonych TS) → <strong>Tak</strong>.',
             'Toast „Wysłano prośbę" potwierdza przyjęcie; po ok. 30 s kolumna <strong>CCtool zwalid.</strong> '
             'zmienia się na zieloną.',
             '⚠ Wersja BACKUP musi być <strong>wyższa</strong> niż wersja IVA z Perun — przy równej lub niższej '
             'wysyłka jest blokowana (ACK kod 40 „Backup version lower").',
         ],
         img=['screens/ccm/ccm-143.png', 'screens/ccm/ccm-144.png', 'screens/ccm/ccm-145.png',
              'screens/ccm/ccm-147.png', 'screens/ccm/ccm-148.png', 'screens/ccm/ccm-149.png'],
         ikony=['screens/ccm/ccm-146.png']),
    dict(id='c13', tytul='C.13 — Pomoc i instrukcja użytkownika',
         kroki=[
             'Przycisk <strong>Pomoc</strong> w nagłówku pulpitu, obok przycisku <strong>Legenda</strong>, '
             'otwiera w nowym oknie „Instrukcję Użytkownika obsługującego proces ID" w formacie PDF.',
             'Treść tej instrukcji jest przepisana do niniejszej procedury — mapa pokrycia zamyka ten '
             'rozdział, więc sięganie po plik PDF nie jest potrzebne.',
         ],
         img=['screens/ccm/ccm-090.png'],
         ikony=['screens/ccm/ccm-089.png']),
    dict(id='c14', tytul='C.14 — Praca na kilku pulpitach jednocześnie',
         kroki=[
             'Każde otwarcie pulpitu ikoną <strong>oka 👁</strong> uruchamia nową kartę przeglądarki. '
             'Nazwa karty odpowiada nazwie pulpitu, więc pulpity rozpoznajesz bez przełączania.',
             'Na dyżurze trzymaj otwarte równolegle: pulpit iteracji śróddziennej, pulpit '
             '<strong>„IDCC (do 3C) z ATC i SFTP"</strong> (tor ATC i kolumna sFTP) oraz pulpit IDCC(a).',
             'Każda karta ma własną dobę handlową i własny licznik odświeżania. Po zmianie doby na jednej '
             'karcie sprawdź pozostałe, zanim wykonasz na nich czynność ręczną.',
         ],
         img=['screens/ccm/ccm-015.png']),
    dict(id='c15', tytul='C.15 — Ustawienia widoku pulpitu',
         kroki=[
             'Tryb edycji włącz ikoną <strong>koła zębatego</strong> obok przycisku „Odśwież". '
             'Pojawiają się cztery ikony: zmniejszenie czcionki, zwiększenie czcionki, zapis zmian '
             'i porzucenie zmian.',
             'Kolumny o zmiennej szerokości podświetlają się na zielono. Najedź na podświetlony obszar, '
             'kliknij i przeciągnij krawędź w lewo lub w prawo.',
             'Zmiany zatwierdź przyciskiem zapisu. Porzucenie zmian przywraca układ sprzed edycji.',
             'Zalecenie: układ kolumn ustaw na początku dyżuru, zanim zaczniesz obserwować kafelki.',
         ],
         img=['screens/ccm/ccm-087.png'],
         ikony=['screens/ccm/ccm-083.png', 'screens/ccm/ccm-084.png', 'screens/ccm/ccm-086.png',
                'screens/ccm/ccm-085.png']),
    dict(id='c16', tytul='C.16 — Grupowanie obszarów i pozycji, blokada widoku',
         kroki=[
             'Obszary zgrupowane zwijaj i rozwijaj strzałkami w nagłówku obszaru: '
             '<strong>strzałka w dół</strong> rozwija, <strong>strzałka w górę</strong> zwija.',
             'Zgrupowane pozycje (przepływy w obszarze) mają własne strzałki i rozwijają się '
             '<strong>automatycznie</strong> według reguł zdefiniowanych przez administratora aplikacji.',
             'Ikona <strong>kłódki</strong> w prawym górnym rogu przełącza tryb widoku: '
             '<strong>niebieska</strong> — przy każdym odświeżeniu obowiązują reguły administratora; '
             '<strong>czerwona</strong> — widok zablokowany, odświeżenie nie zwija ani nie rozwija pozycji.',
             'Blokada obowiązuje na wszystkich dobach biznesowych danego pulpitu. Odświeżenie pulpitu jej '
             'nie zdejmuje, przeładowanie aplikacji — tak.',
             'Zalecenie: przed czynnością ręczną na składowej agregatu zablokuj widok kłódką, żeby '
             'automatyczne zwinięcie pozycji nie ukryło wiersza w trakcie pracy.',
         ],
         img=['screens/ccm/ccm-104.png', 'screens/ccm/ccm-102.png', 'screens/ccm/ccm-098.png'],
         ikony=['screens/ccm/ccm-095.png', 'screens/ccm/ccm-096.png', 'screens/ccm/ccm-105.png',
                'screens/ccm/ccm-108.png']),
    dict(id='c17', tytul='C.17 — Wysyłka wyjątków: pliki IVA_ATC i raporty z Perun',
         kroki=[
             'Dotyczy pozycji, dla których CCM dopuszcza wysyłkę pliku w formacie wygenerowanym przez sFTP: '
             '<strong>FIDx-710_ATC</strong> oraz <strong>raportów walidacyjnych z Perun4V</strong>.',
             'Przebieg jest taki sam jak przy zwykłej wysyłce ręcznej (<a href="#c9">C.9</a>): '
             'LPM na kafelek → <strong>Wyślij</strong> → wskaż plik → zatwierdź.',
             'Nazwa pliku musi odpowiadać masce przepływu — inaczej wysyłka kończy się błędem '
             '<strong>kod 39</strong> (nazwa) albo <strong>kod 40</strong> (data). Maski obowiązujące dla '
             'wyjątków zebrano w tabeli poniżej.',
             'Po prawidłowej wysyłce komunikat w rogu potwierdza przyjęcie pliku, a wiersz pozycji '
             'przyjmuje status wysłania ręcznego.',
         ],
         tabela=dict(
             tytul='Maski plików dopuszczonych do wysyłki wyjątkowej',
             head=['Pozycja', 'Przepływ', 'Maska nazwy pliku'],
             rows=[
                 ['FID2-710_ATC', 'FID2-710_ATC-SFTP_PERUN-MINIO_CCA',
                  'rrrrmmdd-FID2-710-v*-10XPL-TSO------P-to-10V1001C--00264T.xml'],
                 ['FID3C-710', 'FID3C-710_SFTP_PERUN-EDX_KAFKA_CCCTOOL',
                  'rrrrmmdd-FID3C-710-v*-10XPL-TSO------P-to-10V1001C--00264T.xml'],
                 ['RAP_PERUN_ID2', 'RAP_PERUN_ID2-SFTP_PERUN2-MINIO_CCA',
                  'rrrrmmdd_*_Validation_Reports.zip'],
                 ['RAP_PERUN_ID2_ATC', 'RAP_PERUN_ID2_ATC-SFTP_PERUN2-MINIO_CCA',
                  'rrrrmmdd_*_Validation_Reports.zip'],
                 ['RAP_PERUN_ID3C', 'RAP_PERUN_ID3C-SFTP_PERUN2-MINIO_CCA',
                  'rrrrmmdd_*_Validation_Reports.zip'],
                 ['RAP_PERUN_ID3C_ATC', 'RAP_PERUN_ID3C_ATC-SFTP_PERUN2-MINIO_CCA',
                  'rrrrmmdd_*_Validation_Reports.zip'],
             ],
             stopka='Gwiazdka oznacza numer wersji pliku (dla raportów: numer generowanego pliku).'),
         img=['screens/ccm/ccm-125.png', 'screens/ccm/ccm-126.png', 'screens/ccm/ccm-127.png',
              'screens/ccm/ccm-128.png', 'screens/ccm/ccm-129.png', 'screens/ccm/ccm-130.png']),
    dict(id='c18', tytul='C.18 — Kontrola rozmiaru pliku i opóźnienia ACK',
         kroki=[
             'Status <strong>czerwony z wykrzyknikiem</strong> oznacza, że dostarczony plik jest mniejszy '
             'niż minimalny rozmiar zdefiniowany w konfiguracji pulpitu.',
             'Monitorowany jest rozmiar pliku trafiającego do bucketu MinIO. Dla plików spakowanych '
             'prezentowany rozmiar dotyczy archiwum, nie zawartości.',
             'Rozmiar sprawdź przez LPM na kafelek → <strong>Informacje</strong>: otrzymany rozmiar, '
             'oczekiwany rozmiar i lokalizacja pliku. Okno zamknij przyciskiem <strong>Zamknij</strong>.',
             'Dla pozycji oczekujących na ACK obowiązuje skonfigurowane opóźnienie monitorowania: do jego '
             'upływu dymek kafelka podaje <strong>czas pozostały</strong> do sygnalizacji braku ACK.',
             'Po upływie opóźnienia status zmienia się na <strong>czerwony ze znakiem zapytania</strong>, '
             'a dymek podaje czas, jaki upłynął w oczekiwaniu na ACK.',
         ],
         img=['screens/ccm/ccm-138.png', 'screens/ccm/ccm-139.png', 'screens/ccm/ccm-140.png',
              'screens/ccm/ccm-141.png'],
         ikony=['screens/ccm/ccm-137.png', 'screens/ccm/ccm-142.png']),
]


ACTION_BY_ID = {a['id']: a for a in CCM_ACTIONS}


def refshot(ref, extra=()):
    """Powiela ekran w miejscu odwołania do czynności ręcznej (#c1…#c13).

    Czytelnik nie musi skakać do rozdz. 3: kluczowy ekran czynności powtarzany jest
    przy czynności dyspozytorskiej lub fallbacku, który się na nią powołuje."""
    a = ACTION_BY_ID.get((ref or '').lstrip('#'))
    if not a:
        return ''
    files = [f for f in list(a.get('img', []))[:2] + list(extra) if f in BYFILE]
    if not files:
        return ''
    figs = ''.join(shot(f, cls='shot ref') for f in files)
    tyt = a['tytul'].split('—')[-1].strip()
    return (f'<div class="refbox"><div class="reflab">Ekran z czynności '
            f'<a href="{ref}">{esc(a["tytul"].split("—")[0].strip())}</a>: {esc(tyt)}</div>'
            f'<div class="grid tight">{figs}</div></div>')


# odwołania tekstowe do operacji w CCM → czynność ręczna, której ekran należy powielić
TEXT2ACTION = [
    (r'(?i:Wyślij do CCTool|backup do CCTool|wyśl\w* .{0,30}backup|backup.{0,60}(?:wyśl|wysyłk)|'
     r'wysyłk\w* .{0,20}backup)', 'c12'),
    (r'[Ss]tatus(?:em)? ręczn|„R"|Ustaw status|Przywróć status', 'c11'),
    (r'po CET.{0,40}wyślij|Wyślij po CET', 'c10'),
    (r'Manual Upload w CCCt|→ *Manual Upload|wysyłk[aęi] ręczn|wyślij ręcznie|ręcznie wgraj|'
     r'ręczna wysyłka|wgraj (?:plik|dane|paczk)', 'c9'),
    (r'PPM.{0,30}Pobierz|pobierz plik z pulpitu', 'c8'),
    (r'[Rr]ozwiń agregat|rozwinięci[ue] agregatu', 'c7'),
    (r'okno „Informacje|→ *Informacje|dymek kafelka', 'c6'),
    (r'tryb odświeżania na ultraszybki|przełącz.{0,20}ultraszybk', 'c3'),
]


def auto_refshot(text, used_ref=''):
    """Ekran powielony na podstawie odwołania tekstowego do operacji w CCM."""
    plain = re.sub(r'<[^>]+>', '', text or '')
    for pat, aid in TEXT2ACTION:
        if aid == (used_ref or '').lstrip('#'):
            continue
        if re.search(pat, plain):
            return refshot('#' + aid)
    return ''


def render_ccm_actions():
    out = []
    for a in CCM_ACTIONS:
        kroki = ''.join(f'<li>{k}</li>' for k in a['kroki'])
        out.append(f'<div class="cact" id="{a["id"]}"><h3>{esc(a["tytul"])}</h3>'
                   f'<ol class="steps">{kroki}</ol>'
                   f'{ctabela(a.get("tabela"))}'
                   f'{shots(a.get("img", []))}'
                   f'{("<p class=iconshead>Elementy interfejsu (rozmiar rzeczywisty):</p>" + iconstrip(a["ikony"])) if a.get("ikony") else ""}'
                   f'</div>')
    return '\n'.join(out)


def ctabela(t):
    """Tabela danych wewnątrz czynności ręcznej (np. maski plików przy wysyłce wyjątkowej)."""
    if not t:
        return ''
    head = ''.join(f'<th>{esc(h)}</th>' for h in t['head'])
    rows = ''.join('<tr>' + ''.join(f'<td><code>{esc(c)}</code></td>' if i else f'<td>{esc(c)}</td>'
                                    for i, c in enumerate(r)) + '</tr>' for r in t['rows'])
    stopka = f'<p class="note">{esc(t["stopka"])}</p>' if t.get('stopka') else ''
    return (f'<p class="iconshead">{esc(t["tytul"])}:</p>'
            f'<table class="ref"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>{stopka}')


# ── mapa pokrycia instrukcji użytkownika CCM ──────────────────────────────
# rozdział instrukcji (strona) → miejsce w tej procedurze; dowód, że dokument
# zastępuje plik PDF otwierany przyciskiem „Pomoc" na pulpicie
CCM_MANUAL_MAP = [
    ('Cel i zakres dokumentu, używane skróty', '5', 'Rozdz. <a href="#s1">1</a> i <a href="#bpd">2</a>'),
    ('Logowanie i wybór pulpitu', '6', '<a href="#c1">C.1</a>'),
    ('Wybór pulpitu i doby monitorowanej', '7–9', '<a href="#c1">C.1</a>, <a href="#c2">C.2</a>'),
    ('Praca na pulpicie: tryby odświeżania', '10', '<a href="#c3">C.3</a>'),
    ('Praca na kilku pulpitach', '10', '<a href="#c14">C.14</a>'),
    ('Monitorowanie statusów dokumentów, opis statusów', '11–24',
     '<a href="#s2-legenda">Legenda kafelków</a>, <a href="#c5">C.5</a>, <a href="#c6">C.6</a>, '
     'katalog stanów (rozdz. <a href="#stany">16</a>)'),
    ('Dodatkowe monitorowanie: powiadomienia i ich konfiguracja', '25–27', '<a href="#c4">C.4</a>'),
    ('Ustawienia widoku pulpitu', '27–28', '<a href="#c15">C.15</a>'),
    ('Wyświetlanie instrukcji użytkownika', '28', '<a href="#c13">C.13</a>'),
    ('Wyświetlanie informacji o pliku', '29–30', '<a href="#c6">C.6</a>, <a href="#c18">C.18</a>'),
    ('Grupowanie obszarów i pozycji, blokada kłódką', '30–32',
     '<a href="#c7">C.7</a>, <a href="#c16">C.16</a>'),
    ('Wysyłanie plików z CCM przed upłynięciem CET', '33–36', '<a href="#c9">C.9</a>'),
    ('Wysyłanie plików z CCM po upłynięciu CET', '37', '<a href="#c10">C.10</a>'),
    ('Walidacje wysyłanych plików (maska, data)', '38', '<a href="#c9">C.9</a>, <a href="#c17">C.17</a>'),
    ('Wysyłanie wyjątków dla raportów z Perun i IVA', '39–41', '<a href="#c17">C.17</a>'),
    ('Pobieranie plików z aplikacji CCM', '42–43', '<a href="#c8">C.8</a>'),
    ('Monitorowanie wielkości pliku', '44', '<a href="#c18">C.18</a>'),
    ('Opóźnienie monitorowania plików ACK', '45', '<a href="#c18">C.18</a>'),
    ('Wysyłka IVA BACKUP jako IVA w horyzoncie Intraday', '46–48',
     '<a href="#c12">C.12</a>, tryby zastępcze (rozdz. <a href="#awarie">15</a>)'),
    ('Komunikaty walidacyjne (kody błędów)', '49–50', '<a href="#ccm-kody">Kody 20–75</a>'),
]


def render_ccm_coverage():
    rows = ''.join(f'<tr><td>{esc(tytul)}</td><td class="c">{esc(strona)}</td><td>{gdzie}</td></tr>'
                   for tytul, strona, gdzie in CCM_MANUAL_MAP)
    return (f'<table class="ref"><thead><tr><th>Rozdział instrukcji CCM 2.6</th>'
            f'<th>Strona</th><th>Gdzie w tej procedurze</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


# ── komunikaty walidacyjne CCM (instrukcja użytkownika, str. 49–50) ───────
CCM_KODY = [
    ('Porównanie plików LTA_PSE i F114', '20', 'Błąd przy porównaniu plików',
     'Nie znaleziono pliku do rozpakowania (brak pliku w przesłanej paczce ZIP).',
     'Uzupełnij paczkę o brakujący plik i wyślij ponownie.'),
    ('Porównanie plików LTA_PSE i F114', '21', 'Błąd przy porównaniu plików',
     'Brak wymaganych wpisów ze znacznikiem PL w plikach do porównania.',
     'Sprawdź, czy plik obejmuje obszar PL; przy braku danych PL zgłoś do CCC.'),
    ('Porównanie plików LTA_PSE i F114', '22', 'Błąd przy porównaniu plików',
     'Brak spójności w danych time interval.',
     'Zweryfikuj zakres godzinowy obu plików; rozjazd zgłoś do CCC.'),
    ('Porównanie plików LTA_PSE i F114', '23', 'Błąd przy porównaniu plików',
     'Nieprawidłowa data biznesowa w time interval.',
     'Popraw dobę handlową w pliku i wyślij ponownie.'),
    ('Wysyłka backup', '24', 'Wysyłka backup jest niemożliwa',
     'Nie znaleziono wpisu dla widoku pulpitu o podanym id.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka backup', '27', 'Operacja jest niemożliwa',
     'Nie znaleziono pozycji o podanym id.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka backup', '28', 'Wysyłka backup jest niemożliwa',
     'Nie znaleziono docelowego wpisu widoku pulpitu dla wysyłki dokumentu backupowego.',
     'Zgłoś administratorowi CCM.'),
    ('Wysyłka backup', '30', 'Operacja jest niemożliwa',
     'Nie znaleziono wpisu w definicjach dokumentów dla podanego kodu dokumentu.',
     'Zgłoś administratorowi CCM.'),
    ('Wycofanie statusu ręcznego', '35', 'Zmiana statusu jest niemożliwa',
     'Zmiana statusu nie jest możliwa, ponieważ proces nie istnieje.',
     'Zgłoś administratorowi CCM; stan pozycji odnotuj w karcie dyżuru.'),
    ('Wysyłka pliku', '37', 'Wysyłka pliku jest niemożliwa',
     'Brak konfiguracji maski pliku w Connectorze.',
     'Zgłoś administratorowi CCM; plik dostarcz kanałem zastępczym.'),
    ('Wysyłka pliku', '38', 'Wysyłka pliku jest niemożliwa',
     'Brak wpisu w bazie danych o podanym przepływie.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka pliku', '39', 'Niepoprawna nazwa pliku',
     'Nazwa pliku niezgodna z maską pliku (wzór maski znajduje się w definicji przepływu w CN2).',
     'Popraw nazwę zgodnie z maską (<a href="#maski">rozdz. maski plików</a>) i ponów wysyłkę.'),
    ('Wysyłka pliku', '40', 'Niepoprawna nazwa pliku',
     'Nieprawidłowa data w nazwie pliku; data musi być zgodna z monitorowaną dobą.',
     'Popraw datę w nazwie albo przełącz pulpit na właściwą dobę (<a href="#c2">C.2</a>).'),
    ('Wysyłka pliku', '41', 'Wysyłka pliku jest niemożliwa',
     'Brak konfiguracji dla dokumentu, pliku XML.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka pliku', '42', 'Wysyłka pliku jest niemożliwa',
     'Błąd konfiguracji MinIO: nie znaleziono bucketu po kluczu.', 'Zgłoś administratorowi CCM.'),
    ('Pobranie pliku', '43', 'Operacja nie jest możliwa',
     'Nie znaleziono wpisu widoku pulpitu o podanym id.', 'Zgłoś administratorowi CCM.'),
    ('Pobranie pliku', '44', 'Pobranie pliku jest niemożliwe',
     'Pobranie pliku dostępne tylko dla statusu dostarczony albo gdy wielkość pliku jest nieprawidłowa.',
     'Poczekaj na dostarczenie pliku; przy pilnej potrzebie pobierz plik z MinIO.'),
    ('Wyświetlanie pulpitu', '50', 'Nie znaleziono pulpitu o podanym ID',
     'Pulpit o podanym ID nie istnieje.', 'Zgłoś administratorowi CCM.'),
    ('Wyświetlanie pulpitu', '51', 'Pulpit o podanym ID nie jest aktywny',
     'Pulpit o podanym id nie jest aktywny.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka pliku z poziomu CCM', '72', 'Brak konfiguracji inkrementacji wersji zawartości pliku',
     'Brak utworzonej konfiguracji do wysyłki pliku.', 'Zgłoś administratorowi CCM.'),
    ('Wysyłka pliku z poziomu CCM', '73', 'Numery wersji w nazwie i w zawartości pliku nie zgadzają się',
     'Numery wersji w nazwie pliku i w zawartości pliku nie zgadzają się.',
     'Popraw numer wersji w nazwie albo w treści pliku i ponów wysyłkę.'),
    ('Automatyczna wysyłka IVA Backup', '74', 'Błąd podczas wykonywania akcji dla pulpitu',
     'Błąd podczas uruchamiania automatu do wysyłki backup.',
     'Uruchom wysyłkę ręcznie (<a href="#c12">C.12</a>); przy powtórzeniu zgłoś administratorowi CCM.'),
    ('Ustawianie statusu ręcznego', '75', 'Zmiana statusu zablokowana',
     'Status IN_PROGRESS: trwa inna operacja na tym dokumencie.',
     'Poczekaj na zakończenie operacji i powtórz nadanie statusu (<a href="#c11">C.11</a>).'),
]


def render_ccm_kody():
    rows = ''.join(f'<tr><td>{esc(akcja)}</td><td class="c">{esc(kod)}</td><td>{esc(blad)}</td>'
                   f'<td>{esc(tresc)}</td><td>{reakcja}</td></tr>'
                   for akcja, kod, blad, tresc, reakcja in CCM_KODY)
    return (f'<table class="ref"><thead><tr><th>Akcja</th><th>Kod</th><th>Błąd</th>'
            f'<th>Pełny komunikat</th><th>Reakcja dyżurna</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


# ══════════════════════════════════════════════════════════════════════════
# 4a. KARTA DOKUMENTU (metryka, historia zmian, źródła, system oznaczeń)
# ══════════════════════════════════════════════════════════════════════════
DOPISZ = '<span class="fill">[do uzupełnienia]</span>'

METRYKA = [
    ('Identyfikator dokumentu', DOPISZ),
    ('Tytuł', DOCTYTUL),
    ('Wersja', DOCVER),
    ('Data wydania', DOCDATE),
    ('Status', DOPISZ),
    ('Właściciel merytoryczny', DOPISZ),
    ('Autor', DOPISZ),
    ('Zatwierdził', DOPISZ),
    ('Obowiązuje od', DOPISZ),
    ('Następny przegląd', DOPISZ),
    ('Klasyfikacja informacji', DOPISZ),
]

HISTORIA = [
    ('v5.2', '06.2026', 'Pierwsza pełna procedura IDCC z monitorowaniem CCM: kafelki, stany, '
                        'pulpit i instrukcja dyspozytora.'),
    ('v6', '25.06.2026', 'Przebudowa na dokument z ekranami: katalog plików FIDx ze stanami, '
                         'narzędzia, procedury P01–P06, ryzyka U01–U23.'),
    ('v7', '14.07.2026', 'Harmonogram HLBP, przebieg nominalny i scenariusze B1–B4, pełna baza '
                         'ryzyk R01–R29, kontakty operacyjne, warstwa komentarzy recenzenta.'),
    ('v8.0', '31.07.2026', 'Układ prowadzący przez dyżur (6 części), jeden uniwersalny pulpit '
                           'FIDx dla iteracji śróddziennych, czynności A/D/F przy każdej fazie, '
                           'treść dokumentów źródłowych przepisana do procedury.'),
]

# dokument źródłowy → wersja, data, sposób wykorzystania, miejsce w procedurze
ZRODLA = [
    ('Instrukcja Użytkownika obsługującego proces ID (CCM)', '2.6', '24.03.2026',
     'Przepisana na kroki dyspozytorskie (aplikacja CCM 1.0.15.2)',
     '<a href="#s3">Obsługa CCM</a>, <a href="#ccm-pokrycie">mapa pokrycia</a>'),
    ('FBA_TSO_NOR_03: Walidacja domeny FBA, tryb normalny', '0.21', '—',
     'Przepisana w całości', '<a href="#nor03">Procedura źródłowa NOR_03</a>'),
    ('FBA_TSO_BUP_03: Walidacja domeny FBA, tryb backupowy', '0.31', '01.08.2025',
     'Przepisana w całości', '<a href="#bup03">Procedura źródłowa BUP_03</a>'),
    ('Core IDCC Business Process Description (BPD)', '—', '—',
     'Wyciąg kroków istotnych dla PSE', '<a href="#bpd">Kontekst procesu</a>'),
    ('Email Templates for Go live Core IDCC', '—', '—',
     'Komplet szablonów maili operacyjnych', '<a href="#maile">Szablony maili</a>'),
    ('HLBP draft timings CCCt', '4.2 v1', '—',
     'Bramki czasowe i harmonogram faz', '<a href="#harmonogram">Harmonogram HLBP</a>'),
    ('Procedura skrócona IDCC_bcd', '4.1', '—',
     'Wartości operacyjne bramek TET/CET', '<a href="#s2-czasy">Bramki czasowe</a>'),
    ('Procedura IDCC TSO', '5.2', '—',
     'Zasady szczególne i scenariusze S.1–S.13', '<a href="#zasady">Zasady szczególne</a>'),
    ('Procedura ręcznej generacji GLSK/CBCORA/RA (KreatorIDCF)', '—', '—',
     'Przepisana w całości', '<a href="#kreator">Ręczna generacja w KreatorIDCF</a>'),
    ('AC manuall ZP', '—', '—',
     'Ręczne pobranie AC z ZP (procedura P02)', '<a href="#procedury">Procedury P01–P06</a>'),
    ('Baza stanów kafelków (staticHints) i opisy pulpitu z Confluence', '—', '—',
     'Źródło 313 stanów i opisów pozycji pulpitu', '<a href="#stany">Katalog stanów</a>'),
    ('Pełna baza ryzyk IDCC R01–R29 i inwentarz IDCC', '—', '—',
     'Karty ryzyk, narzędzia, procedury, buckety', '<a href="#ryzyka">Ryzyka</a>'),
]

OZNACZENIA = [
    ('Rozdziały', '1, 2, 3…', 'Numeracja ciągła w sześciu częściach; numer nadawany przy budowie '
                              'dokumentu, więc odsyłacze w tekście zawsze są aktualne.'),
    ('Czynności ręczne w CCM', 'C.1 … C.18',
     'Pojedyncze operacje w interfejsie pulpitu, opisane krok po kroku z ekranami.'),
    ('Fazy iteracji', 'A1 … A6 (grupa I), F0 … F7 (grupa II)',
     'Etapy procesu w kolejności obszarów na pulpicie.'),
    ('Czynności w fazie', 'A, D, F z numerem fazy (np. D3.2, Fa2.1)',
     'A: automatyczna, D: dyspozytorska, F: fallbackowa (awaryjna).'),
    ('Procedury reagowania', 'P01 … P06', 'Powtarzalne procedury przywołane przy ryzykach.'),
    ('Ryzyka', 'R01 … R29 (karty), U01 … U23 (kody uniwersalne)',
     'Karta ryzyka opisuje wpływ i postępowanie; kod U wskazuje ryzyko przy stanie kafelka.'),
    ('Kody błędów', 'ACK 0 … 42 (CCCt), 20 … 75 (CCM)',
     'ACK dotyczy losu pliku po wysłaniu, kody CCM odrzucenia operacji na pulpicie.'),
    ('Scenariusze awaryjne', 'B1 … B4, S.1 … S.13, ID2_x / ID3C_x / ID3_x',
     'Tryby zastępcze, scenariusze z procedury v5.2 i numery scenariuszy z BPD.'),
]


# rola → zakres odpowiedzialności, kiedy angażowana, kanał
ROLE = [
    ('Dyspozytor, stanowisko 5', 'Generowanie i wysyłka danych PSE: KreatorIDCF, publikacja przez '
     'Connector 2.0, wysyłki ręczne z CCM i Manual Upload w CCCt.',
     'Przez cały dyżur; w trybie backupowym wykonuje procedury P01–P05.', 'stanowisko w KDM'),
    ('Dyspozytor, stanowisko 6', 'Kontrola dostarczenia i walidacji w CCM, odczyt raportów CCA, '
     'prowadzenie zapisów i zgłoszeń.',
     'Przez cały dyżur; zgłasza braki i błędy stwierdzone na pulpicie.', 'stanowisko w KDM'),
    ('CCC: TSCNET', 'Operator Core CC Tool: decyzje o backupie centralnym, przerwaniu i wznowieniu '
     'obliczeń, przejęciu procesu przez TSO.',
     'Gdy brak wyniku centralnego, kill procesu, awaria CCCt lub decyzja o trybie zastępczym.',
     '<a href="#kontakty">telefon i e-mail</a>'),
    ('CCC: Coreso', 'Scalanie CGM i prowadzenie obliczeń w oknie walidacji.',
     'Przy problemach z modelem wejściowym i przebiegiem walidacji.',
     '<a href="#kontakty">telefon i e-mail</a>'),
    ('USY: helpdesk IDCC', 'Utrzymanie Core CC Tool: dostęp do GUI, pliki, obliczenia.',
     'Gdy CCCt nie przyjmuje pliku, brak dostępu lub błąd obliczeń.',
     '<a href="#kontakty">helpdesk</a>'),
    ('USY: ECP/EDX', 'Kanał wymiany ECP/EDX między PSE a CCCt.',
     'Przy awarii transportu ECP/EDX (scenariusz <a href="#B4">B4</a>).',
     '<a href="#kontakty">helpdesk</a>'),
    ('Administrator CCM', 'Konfiguracja pulpitu: definicje przepływów i masek, reguły zwijania '
     'pozycji, opóźnienia monitorowania ACK, minimalne rozmiary plików.',
     'Gdy CCM odrzuca operację komunikatem administracyjnym '
     '(<a href="#ccm-kody">kody 20–75</a>) lub pulpit prezentuje dane niezgodnie z procesem.',
     'zgłoszenie przez CIZ/WPO'),
    ('PSE Innowacje', 'Connector 2.0, transport sFTP, repozytorium MinIO, aplikacja CCM.',
     'Przy awarii transportu lub repozytorium oraz przy każdym zgłoszeniu ryzyka.',
     '<a href="#kontakty">zgłoszenie przez CIZ/WPO</a>'),
    ('CIZ / WPO', 'Rejestracja incydentu i ryzyka po stronie PSE.',
     'Zawsze, gdy wystąpiło ryzyko lub działanie backupowe.',
     '<a href="#kontakty">zgłoszenie wewnętrzne</a>'),
]

ESKALACJA = [
    ('1', 'Dyspozytor PSE', 'Automat nie dostarczył pliku do bramki TET albo kafelek pokazuje błąd.',
     'Uruchom działanie backupowe opisane przy fazie: fallback F danej fazy albo procedura P01–P06.',
     'Do bramki CET tej pozycji.'),
    ('2', 'CCC (TSCNET / Coreso), USY, administrator CCM',
     'Działanie backupowe nie zamyka sprawy przed CET, brak wyniku centralnego albo narzędzie '
     'odmawia operacji.',
     'Zadzwoń do właściwego podmiotu wg tabeli kontaktów; ustal tryb dalszego postępowania '
     'i odnotuj ustalenia.', 'Niezwłocznie po stwierdzeniu, że poziom 1 nie wystarcza.'),
    ('3', 'CIZ, WPO, PSE Innowacje', 'Wystąpiło ryzyko procesowe: działanie backupowe, wysyłka po '
     'CET, brak dostarczenia w CET, awaria narzędzia.',
     'Zgłoś incydent i ryzyko. Zgłoszenie jest obowiązkowe niezależnie od tego, czy poziom 1 lub 2 '
     'zamknął sprawę.', 'Tego samego dyżuru.'),
]


def render_role():
    rows = ''.join(f'<tr><td><strong>{esc(rola)}</strong></td><td>{zakres}</td><td>{kiedy}</td>'
                   f'<td>{kanal}</td></tr>' for rola, zakres, kiedy, kanal in ROLE)
    esk = ''.join(f'<tr><td class="c"><strong>{esc(p)}</strong></td><td>{esc(kto)}</td>'
                  f'<td>{wyzw}</td><td>{dzial}</td><td>{esc(term)}</td></tr>'
                  for p, kto, wyzw, dzial, term in ESKALACJA)
    return f"""<h3 id="role">§ Role, odpowiedzialności i eskalacja</h3>
<p>Proces prowadzą dwa stanowiska dyspozytorskie, wspierane przez podmioty zewnętrzne
i utrzymanie. Numery telefonów i adresy zebrano w rozdziale
<a href="#kontakty">Kontakty operacyjne</a>.</p>
<table class="ref"><thead><tr><th>Rola</th><th>Zakres odpowiedzialności</th>
<th>Kiedy angażowana</th><th>Kanał</th></tr></thead><tbody>{rows}</tbody></table>

<p class="iconshead">Drabina eskalacji:</p>
<table class="ref"><thead><tr><th>Poziom</th><th>Kto</th><th>Wyzwalacz</th><th>Działanie</th>
<th>Termin</th></tr></thead><tbody>{esk}</tbody></table>
<p class="note">Zgłoszenie telefoniczne nie zastępuje wpisu w <a href="#karta-a4">karcie A.4</a>
ani zgłoszenia ryzyka do CIZ, WPO i PSE Innowacje.</p>"""


def render_karta():
    """Karta dokumentu: metryka, historia zmian, zasady stosowania, oznaczenia, źródła."""
    met = ''.join(f'<tr><th>{esc(k)}</th><td>{v}</td></tr>' for k, v in METRYKA)
    hist = ''.join(f'<tr><td class="c">{esc(w)}</td><td class="c">{esc(d)}</td><td>{esc(o)}</td></tr>'
                   for w, d, o in HISTORIA)
    zr = ''.join(f'<tr><td>{esc(n)}</td><td class="c">{esc(w)}</td><td class="c">{esc(d)}</td>'
                 f'<td>{esc(s)}</td><td>{g}</td></tr>' for n, w, d, s, g in ZRODLA)
    ozn = ''.join(f'<tr><td>{esc(co)}</td><td class="c"><code>{esc(sym)}</code></td><td>{esc(op)}</td></tr>'
                  for co, sym, op in OZNACZENIA)
    return f"""
<h2 id="karta">Karta dokumentu</h2>
<p class="lead">Dane ewidencyjne procedury, zakres jej stosowania i wykaz dokumentów, z których
została zbudowana. Pola oznaczone <span class="fill">[do uzupełnienia]</span> wypełnia właściciel
dokumentu przed wydaniem.</p>

<h3 id="karta-metryka">Metryka</h3>
<table class="ref meta2"><tbody>{met}</tbody></table>

<h3 id="karta-historia">Historia zmian</h3>
<table class="ref"><thead><tr><th>Wersja</th><th>Data</th><th>Zakres zmian</th></tr></thead>
<tbody>{hist}</tbody></table>

<h3 id="karta-zasady">Zasady stosowania procedury</h3>
<ul class="kv">
<li><b>Zakres obowiązywania:</b> stanowisko dyspozytorskie prowadzące proces IDCC w KDM,
w każdej iteracji IDCC(a)–(e), przez całą dobę.</li>
<li><b>Pierwszeństwo:</b> instrukcje ruchowe i polecenia dyspozytorskie PSE mają pierwszeństwo
przed tą procedurą. Procedura opisuje sposób prowadzenia procesu, nie zastępuje decyzji
ruchowych.</li>
<li><b>Odstępstwo:</b> odstąpienie od kroku procedury dopuszczalne jest wyłącznie wtedy, gdy
utrzymanie kroku zagraża dotrzymaniu CET albo bezpieczeństwu pracy systemu. Odstępstwo
odnotuj w <a href="#karta-a4">karcie A.4</a> wraz z przyczyną i zgłoś do CIZ, WPO i PSE
Innowacje.</li>
<li><b>Błąd w procedurze:</b> rozbieżność między dokumentem a zachowaniem systemu zgłoś
właścicielowi dokumentu; do czasu poprawki stosuj zapis w
<a href="#todo">rejestrze kwestii otwartych</a>.</li>
<li><b>Przegląd:</b> po każdej zmianie CCM, Core CC Tool, Perun4V lub BPD, nie rzadziej niż
{DOPISZ}.</li>
<li><b>Forma obowiązująca:</b> plik HTML. Wydruk PDF jest kopią informacyjną, ważną na dzień
wygenerowania podany w stopce.</li>
</ul>

<h3 id="karta-oznaczenia">System oznaczeń</h3>
<p>Dokument posługuje się stałymi identyfikatorami. Każdy z nich jest jednocześnie kotwicą,
więc odsyłacz prowadzi wprost do opisu.</p>
<table class="ref"><thead><tr><th>Element</th><th>Oznaczenie</th><th>Znaczenie</th></tr></thead>
<tbody>{ozn}</tbody></table>

<h3 id="karta-zrodla">Dokumenty źródłowe</h3>
<p>Treść wymienionych dokumentów została przeniesiona do tej procedury w zakresie podanym
w kolumnie „Sposób wykorzystania". Sięganie po pliki źródłowe podczas dyżuru nie jest potrzebne.</p>
<table class="ref"><thead><tr><th>Dokument</th><th>Wersja</th><th>Data</th>
<th>Sposób wykorzystania</th><th>Gdzie w procedurze</th></tr></thead>
<tbody>{zr}</tbody></table>
"""


# ══════════════════════════════════════════════════════════════════════════
# 5. KATALOG STANÓW KAFELKÓW (uniwersalny)
# ══════════════════════════════════════════════════════════════════════════
CARD_ORDER = ['FIDx-607', 'FIDx-617', 'PERUN_IDx', 'FIDx-610', 'FIDx-620', 'FIDx-632', 'FIDx-645',
              'FIDx-657', 'FIDx-659', 'FIDx-665', 'FIDx-701', 'XIDx_RA', 'FIDx-882', 'FIDx-710',
              'RAP_PERUN_IDx', 'FIDx-701_ATC', 'PERUN_IDx_ATC', 'FIDx-710_ATC', 'RAP_PERUN_IDx_ATC',
              'FIDx-928', 'FIDx-831', 'FIDx-921', 'FID1-250', 'DACF_IGM_UCT']


def render_state_cards():
    out, done = [], set()
    order = CARD_ORDER + [c for c in UHINTS if c not in CARD_ORDER]
    for code in order:
        if code in done or code not in UHINTS:
            continue
        done.add(code)
        d = UHINTS[code]
        meta = meta_row(code)
        t = times_row(code)
        tt = ' · '.join(f'{it} {v[0]}/{v[1]}' for it, v in t.items()) if t else '—'
        rows, kats = [], Counter()
        for s in d['states']:
            tiles = ''.join(tile(cn, en) for cn, en in s['cols'])
            k = kategoria(code, s['cols'])
            kats[k] += 1
            rows.append(f'<tr data-kat="{k}"><td class="tiles">{tiles}</td>'
                        f'<td class="katcol">{kat_badge(k)}</td><td>{univ_text(s["sit"])}</td>'
                        f'<td class="proc">{univ_text(s["proc"])}</td></tr>')
        anchor = 'st-' + re.sub(r'[^A-Za-z0-9]+', '-', code)
        licznik = ' '.join(f'<span class="kat kat{k} mini" title="{esc(KAT_OPIS[k][1])}">'
                           f'{k} {kats[k]}</span>' for k in 'ABCD' if kats[k])
        out.append(
            f'<details class="card" id="{anchor}"><summary><span class="ccode">{esc(code)}</span> '
            f'<span class="cname">{esc(d["name"])}</span> <span class="cnt">{len(d["states"])} stanów</span> '
            f'<span class="katsum">{licznik}</span></summary>'
            f'<div class="cmeta"><p><strong>Opis:</strong> {esc(meta.get("opis", "—"))}</p>'
            f'<p><strong>Ścieżka pliku:</strong> {esc(meta.get("sciezka", "—"))}</p>'
            f'<p><strong>Źródło:</strong> {esc(meta.get("zrodlo", "—"))} &nbsp;|&nbsp; '
            f'<strong>Profil pulpitu:</strong> {esc(meta.get("profil", "—"))} &nbsp;|&nbsp; '
            f'<strong>TET/CET:</strong> {esc(tt)}</p></div>'
            f'<table class="states"><thead><tr><th>Kafelki na pulpicie</th><th>Kategoria</th>'
            f'<th>Sytuacja</th><th>Procedura awaryjna</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></details>')
    return '\n'.join(out)


def render_kat_legend():
    """Legenda kategorii działania + rozkład stanów w całym katalogu."""
    licz = Counter()
    for code, d in UHINTS.items():
        for s in d['states']:
            licz[kategoria(code, s['cols'])] += 1
    rows = ''.join(
        f'<tr><td class="tl">{kat_badge(k)}</td><td>{esc(KAT_OPIS[k][1])}</td>'
        f'<td class="enum">{licz[k]}</td></tr>' for k in 'ABCD')
    return ('<table class="ref legend katleg"><thead><tr><th>Kategoria</th><th>Co robi dyspozytor</th>'
            f'<th>Stanów</th></tr></thead><tbody>{rows}</tbody></table>')


def render_legend():
    rows = []
    for enum, (lab, cls) in STATUS_PL.items():
        rows.append(f'<tr><td class="tl">{tile_only(enum)}</td><td class="enum"><code>{esc(enum)}</code></td>'
                    f'<td>{esc(lab)}</td></tr>')
    extra = [
        ('img_ccm/status/ziel_puls.png', 'red_pulse',
         'Zielony kafelek z pulsującą czerwoną obwódką — nowa wersja IVA BACKUP wymaga weryfikacji'),
        ('img_ccm/status/szary_jasny.png', 'spinner',
         'Kółko / spinner — trwa wysyłka backupowa CCA → CCTool'),
    ]
    for src, enum, lab in extra:
        if (ROOT / src).exists():
            rows.append(f'<tr><td class="tl"><img class="tile" src="{src}"{wymiary_pliku(src)} alt="{esc(lab)}"></td>'
                        f'<td class="enum"><code>{esc(enum)}</code></td><td>{esc(lab)}</td></tr>')
    return ('<table class="ref legend"><thead><tr><th>Kafelek</th><th>Status w systemie</th>'
            f'<th>Znaczenie</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


# ══════════════════════════════════════════════════════════════════════════
# 6. RYZYKA / ACK / REFERENCJE
# ══════════════════════════════════════════════════════════════════════════
def render_risks():
    t = (ROOT / 'Ryzyka_pelna_baza_IDCC.md').read_text(encoding='utf-8')
    t = t[t.find('<a id="R01">'):]
    h = md2html(t)
    h = h.replace('<h2', '<h5').replace('</h2>', '</h5>')
    h = re.sub(r'<h1([^>]*)>', r'<h4 class="risk-h"\1>', h).replace('</h1>', '</h4>')
    h = h.replace('Inwentarz_IDCC.md#', '#').replace('Karta_ryzyk_IDCC.md#', '#')
    h = h.replace('HTML §9', 'Procedura v5.2 §9')  # czytelne oznaczenie dokumentu źródłowego
    return h


ACK_HTML = inw_slice('## 3.G. Tabela kodów ACK (CCCt)', '<a id="procedures">',
                     '## 3.G. Tabela kodów ACK (CCCt)')
UKODY_HTML = inw_slice('# 3. Ryzyka uniwersalne U01–U23', '## 3.G. Tabela kodów ACK (CCCt)', '')
TODO_HTML = inw_slice('# 7. TODO — do dopytania zespołu CCA / PSE Innowacje', '\n---\n', '')
TOOLS_HTML = inw_slice('# 1. Narzędzia', '# 2. Stany kafelków', '# 1. Narzędzia')
BUCKETS_HTML = inw_slice('# 5. Buckety MinIO', '<a id="matrix">', '# 5. Buckety MinIO')
PROFILE_HTML = inw_slice('<a id="states-3col"></a>', '<a id="risks">', '')
PROC_HTML = inw_slice('# 4. Procedury', '<a id="buckets">', '# 4. Procedury')
MATRIX_HTML = inw_slice('# 6. Mapa relacji', '<a id="todo">', '# 6. Mapa relacji')

for _h in ('TOOLS_HTML', 'BUCKETS_HTML', 'PROFILE_HTML', 'PROC_HTML', 'MATRIX_HTML', 'ACK_HTML',
           'UKODY_HTML', 'TODO_HTML'):
    globals()[_h] = globals()[_h].replace('Inwentarz_IDCC.md#', '#').replace('Karta_ryzyk_IDCC.md#', '#')

def podlisty(h):
    """Zagnieżdżone wypunktowania z markdownu („- ") zamień na listę HTML.

    python-markdown nie rozpoznaje ich wewnątrz pozycji listy i zostawia surowe myślniki
    w jednym akapicie, przez co kroki procedury zlewają się w blok tekstu.
    """
    def repl(m):
        out, buf = [], []
        for ln in m.group(1).split('\n'):
            s = ln.strip()
            if s.startswith('- '):
                buf.append(s[2:].strip())
                continue
            if buf:
                out.append('<ul class="sub">' + ''.join(f'<li>{x}</li>' for x in buf) + '</ul>')
                buf = []
            out.append(ln)
        if buf:
            out.append('<ul class="sub">' + ''.join(f'<li>{x}</li>' for x in buf) + '</ul>')
        return '<li>' + '\n'.join(out) + '</li>'

    return re.sub(r'<li>(.*?)</li>', repl, h, flags=re.S)


# Karty ryzyk wskazują ekran słownie („📷 BUP DA Rys. 12"), ale go nie pokazują.
# Poniżej odwzorowanie na pliki z manifestu; ekrany wolno powtarzać w dokumencie.
RYS2SHOT = [
    # separatorem w źródle jest długi myślnik (dwukropek pojawia się dopiero przy nodash()),
    # dlatego numer rysunku dopasowujemy bez znaku po nim
    (r'CCM Instrukcja v2\.6, Rys\. 1(?!\d)', ['screens/ccm/ccm-000.png']),
    (r'CCM Instrukcja v2\.6, Rys\. 11(?!\d)', ['screens/ccm/ccm-093.png']),
    (r'CCM Instrukcja v2\.6, Rys\. 19(?!\d)', ['screens/ccm/ccm-057.png']),
    (r'CCM Instrukcja v2\.6, sekcja „Grupowanie', ['screens/ccm/ccm-066.png']),
    (r'BUP DA Rys\. 11-13', ['screens/bup/image54.png', 'screens/bup/image26.png',
                             'screens/bup/image30.png']),
    (r'BUP DA Rys\. 11(?![\d-])', ['screens/bup/image54.png']),
    (r'BUP DA Rys\. 12(?!\d)', ['screens/bup/image26.png']),
    (r'BUP DA Rys\. 13(?!\d)', ['screens/bup/image30.png']),
    (r'BUP DA Rys\. 15(?!\d)', ['screens/bup/image29.png']),
    (r'BUP DA Rys\. 21(?!\d)', ['screens/nor/image19.png']),
    (r'BUP DA Rys\. 29(?!\d)', ['screens/bup/image68.png']),
    (r'BUP DA Rys\. 30(?!\d)', ['screens/bup/image66.png']),
    (r'BUP DA Rys\. 31(?!\d)', ['screens/bup/image50.png']),
    (r'BUP DA Rys\. 32(?!\d)', ['screens/bup/image53.png']),
    (r'BUP DA Rys\. 67(?!\d)', ['screens/bup/image84.png']),
    (r'BUP DA Rys\. 98(?!\d)', ['screens/nor/image19.png']),
    (r'BUP DA Rys\. dla Ryzyka 9', ['screens/bup/image50.png']),
    (r'NOR DA Rys\. 7-8', ['screens/nor/image9.png', 'screens/nor/image10.png']),
    (r'NOR DA Rys\. 9(?![\d-])', ['screens/nor/image11.png']),
    (r'NOR DA, sekcja Wczytanie danych', ['screens/bup/image9.png']),
    (r'PDF Dyspozytora v2\.6, s\. 12', ['screens/ccm/ccm-045.png']),
    (r'PDF Dyspozytora v2\.6, s\. 13', ['screens/ccm/ccm-033.png']),
]


def wpnij_rysunki(h, naglowek=r'<h4 class="risk-h"'):
    """Ekrany wskazane w karcie znacznikiem 📷 dołóż na jej końcu.

    Wstawianie w konkretną pozycję listy jest zawodne przy listach zagnieżdżonych,
    dlatego karta dostaje jeden pasek ekranów, w kolejności odwołań w tekście.
    """
    czesci = re.split(f'({naglowek})', h)
    out = []
    for i, cz in enumerate(czesci):
        if i and re.match(naglowek, czesci[i - 1] or ''):
            pliki = []
            for wzor, fs in RYS2SHOT:
                if re.search(wzor, cz):
                    pliki += [f for f in fs if f not in pliki]
            if pliki:
                pasek = ('<p class="note">Ekrany do tej procedury (pozycje oznaczone 📷 '
                         'w krokach powyżej):</p>' + shots(pliki))
                # kartę zamyka akapit z kotwicą następnej karty; ekrany muszą trafić przed nim
                ogon = re.search(r'(\s*<p>\s*<a id="[^"]*"></a>\s*</p>\s*)$', cz)
                cz = (cz[:ogon.start()] + pasek + ogon.group(1)) if ogon else cz + pasek
        out.append(cz)
    return ''.join(out)


def karta_meta(h):
    """Nagłówek karty ryzyka: „Aplikacja … Źródło … U-kod … Wpływ" → lista etykietowana."""
    def repl(m):
        czesci = re.split(r'<strong>([^<]+):</strong>\s*', m.group(1))
        if len(czesci) < 3 or czesci[0].strip():
            return m.group(0)
        punkty = ''.join(f'<li><b>{czesci[i]}:</b> {czesci[i + 1].strip().rstrip("|").strip()}</li>'
                         for i in range(1, len(czesci) - 1, 2))
        return f'<ul class="kv meta">{punkty}</ul>'

    return re.sub(r'<p>(<strong>Aplikacja:</strong>.*?)</p>', repl, h, flags=re.S)


UKODY_HTML = re.sub(r'<a href="Karta_ryzyk_IDCC\.md">[^<]*</a>',
                    '<a href="#rkarty">karty ryzyk R01–R29 (rozdz. 9.2)</a>', UKODY_HTML)
# odesłania do starego dokumentu §9 → nazwa karty ryzyka w tym dokumencie
UKODY_HTML = UKODY_HTML.replace('HTML §9:', 'Karta ryzyka:')
# odesłania „HTML §9: R06" → linki do kart ryzyk z rozdz. 9 (tylko kody, które faktycznie istnieją)
RISKS_HTML = wpnij_rysunki(karta_meta(podlisty(render_risks())))
R_IDS = set(re.findall(r'id="(R\d{2})"', RISKS_HTML))
UKODY_HTML = on_plain_text(UKODY_HTML, lambda t: re.sub(
    r'\bR(\d{2})\b',
    lambda m: f'<a href="#{m.group(0)}">{m.group(0)}</a>' if m.group(0) in R_IDS else m.group(0),
    t))
TODO_HTML = TODO_HTML.replace('HTML §9', 'Procedura v5.2 §9')
TODO_HTML = re.sub(r'<h1([^>]*)>.*?</h1>', '', TODO_HTML, flags=re.S)
TODO_HTML = re.sub(r'<h2([^>]*)>', r'<h5\1>', TODO_HTML).replace('</h2>', '</h5>')


def denumber(h):
    """Nagłówki narzędzi: 'N01 — CCM ...' → 'CCM ...' z zachowaniem kotwicy."""
    return re.sub(r'(<h3[^>]*>)\s*N\d{2}\s*—\s*', r'\1', h)


def reheading(h):
    """Wycinki z Inwentarza wpinamy pod rozdziały v8: h1 (tytuł działu Inwentarza) znika,
    grupy h2 schodzą do h3 bez starej numeracji ('1.A. Wewnętrzne PSE' → 'Wewnętrzne PSE'),
    a wpisy h3 (narzędzia, procedury) do h4."""
    h = re.sub(r'(?is)<h1[^>]*>.*?</h1>\s*', '', h)
    h = re.sub(r'<h3([^>]*)>', r'<h4\1>', h).replace('</h3>', '</h4>')
    h = re.sub(r'<h2([^>]*)>\s*\d+\.[A-Z]\.\s*', r'<h3\1>', h)
    h = re.sub(r'<h2([^>]*)>', r'<h3\1>', h).replace('</h2>', '</h3>')
    return h


TOOLS_HTML = reheading(denumber(TOOLS_HTML))


def add_anchor_shots(frag, spec):
    """Jak add_section_shots, ale kotwica jest pustym <a id> przed nagłówkiem (wycinki Inwentarza).

    Ekrany trafiają na koniec sekcji: przed kolejnym nagłówkiem po nagłówku danej kotwicy.
    """
    for aid, args in spec.items():
        i = frag.find(f'id="{aid}"')
        assert i >= 0, f'brak kotwicy {aid}'
        h = re.search(r'<h[2-6][^>]*>', frag[i:])
        assert h, f'brak nagłówka po kotwicy {aid}'
        tail = i + h.end()
        # kolejną sekcję poprzedza własny akapit z kotwicą; ekrany muszą trafić przed nim,
        # inaczej skok do tej kotwicy ląduje nad ekranami sekcji poprzedniej
        nxt = re.search(r'(?:<p>\s*<a id="[^"]*"></a>\s*</p>\s*)?<h[2-6][^>]*>', frag[tail:])
        pos = tail + (nxt.start() if nxt else len(frag) - tail)
        frag = frag[:pos] + shots(*args) + frag[pos:]
    return frag


# Procedury narzędziowe opisywały klikanie w interfejsach bez pokazania choćby jednego ekranu.
PROC_HTML = add_anchor_shots(PROC_HTML, {
    'proc-ccm': (['screens/ccm/ccm-000.png', 'screens/ccm/ccm-004.png'], {
        'screens/ccm/ccm-000.png': 'Logowanie do CCM pod adresem ccm.spsm.pse.pl',
        'screens/ccm/ccm-004.png': 'Główny pulpit IDCC: lista plików FIDx, czasy graniczne, kolumny statusów'}),
    'proc-cct': (['screens/bup/image54.png', 'screens/bup/image26.png'], {
        'screens/bup/image54.png': 'Core CC Tool: wybór instancji procesu dla wybranej doby',
        'screens/bup/image26.png': 'Message Viewer: lista komunikatów z numerami Message Definition'}),
    'proc-minio': (['screens/bup/image64.png'], {
        'screens/bup/image64.png': 'MinIO: katalog wyjściowy z plikami do pobrania'}),
    'proc-zp': (['screens/ac_zp/image1.png', 'screens/bup/image94.png'], {
        'screens/ac_zp/image1.png': 'ZP: dokument AC z tabelą NTC i zatwierdzoną wersją',
        'screens/bup/image94.png': 'ZP: panel importu dokumentu przed wyborem pliku'}),
    'proc-perun': (['screens/bup/image70.png', 'screens/bup/image79.png'], {
        'screens/bup/image70.png': 'Perun4V: obliczenie zakończone powodzeniem i pobranie plików wyjściowych',
        'screens/bup/image79.png': 'Perun4V: lista obliczeń z wybraną wersją dokumentu'}),
})

# ── kontakty operacyjne (numery do eskalacji telefonicznej) ───────────────
# Dokument w wielu miejscach każe zadzwonić do CCC; numery muszą być w jednym miejscu.
KONTAKTY = [
    ('TSCNET (CCC)', 'operator@tscnet.eu', '+49 89 45554 201',
     'Operator CCCt: decyzje o backupie i przerwaniu obliczeń'),
    ('Coreso (CCC)', 'day-ahead.engineer@coreso.eu', '+32 2 743 21 10',
     'Principal contact, scalanie CGM'),
    ('USY IDCC', 'idcc.helpdesk@unicorn.com', '+420 221 400 540',
     'Helpdesk CCCt: GUI, pliki, obliczenia'),
    ('USY ECP/EDX', 'global-ecp@unicorn.com', '+420 221 400 902',
     'Kanał ECP/EDX (dotyczy scenariusza <a href="#B4">B4</a>)'),
    ('Raport CCA', 'kdm6@pse.pl', '', 'Skrzynka raportów walidacji (<a href="#N11">N11</a>)'),
    ('CIZ / WPO', 'zgłoszenie wewnętrzne PSE', '', 'Rejestracja incydentu i ryzyka'),
    ('PSE Innowacje', 'zgłoszenie przez CIZ/WPO', '',
     'Connector 2.0, sFTP, MinIO (<a href="#N20">N20</a>)'),
]
KONTAKTY_HTML = (
    '<h3 id="kontakty">Kontakty operacyjne i eskalacja</h3>'
    '<p class="lead">Zadzwoń, gdy procedura tego wymaga: brak reakcji systemu w bramce czasowej, '
    'decyzja o backupie, awaria kanału. Zgłoszenie telefoniczne nie zastępuje wpisu w karcie A.4 '
    '(<a href="#P06">P06</a>) ani zgłoszenia ryzyka do CIZ, WPO i PSE Innowacje.</p>'
    '<table class="ref"><thead><tr><th>Podmiot / narzędzie</th><th>E-mail / kanał</th>'
    '<th>Telefon</th><th>Kiedy dzwonisz</th></tr></thead><tbody>'
    + ''.join(f'<tr><td><strong>{esc(p)}</strong></td><td>{esc(m)}</td>'
              f'<td>{esc(t) if t else "brak"}</td><td>{z}</td></tr>'
              for p, m, t, z in KONTAKTY)
    + '</tbody></table>'
    '<p class="note">Pełna lista kontaktów Core (114 pozycji, per TSO): '
    '<i>Core_Operational_Contact_List.xlsx</i>, arkusz „IDCC (TSO only)".</p>')
for _h in ('BUCKETS_HTML', 'PROFILE_HTML', 'PROC_HTML', 'MATRIX_HTML', 'ACK_HTML', 'UKODY_HTML'):
    globals()[_h] = podlisty(reheading(globals()[_h]))
TOOLS_HTML = podlisty(TOOLS_HTML)
# każde narzędzie z własnym interfejsem dostaje ekran; powtórzenia są dozwolone
TOOLS_HTML = add_anchor_shots(TOOLS_HTML, {
    'N01': (['screens/ccm/ccm-004.png'], {
        'screens/ccm/ccm-004.png': 'CCM: pulpit IDCC z listą plików, czasami granicznymi i statusami'}),
    'N02': (['screens/bup/image54.png', 'screens/bup/image26.png'], {
        'screens/bup/image54.png': 'Core CC Tool: wybór instancji procesu dla doby',
        'screens/bup/image26.png': 'Core CC Tool: Message Viewer z listą komunikatów'}),
    'N03': (['screens/nor/image11.png'], {
        'screens/nor/image11.png': 'Perun4V: logi obliczeń zakończonego zadania'}),
    'N04': (['screens/bup/image64.png'], {
        'screens/bup/image64.png': 'MinIO: katalog wyjściowy z plikami do pobrania'}),
    'N06': (['screens/ac_zp/image1.png'], {
        'screens/ac_zp/image1.png': 'ZP: dokument AC z tabelą NTC i zatwierdzoną wersją'}),
    'N08': (['screens_kreatoridcf/log_publikacji.png'], {
        'screens_kreatoridcf/log_publikacji.png':
            'Kreator IDCF: log publikacji GLSK/CBCORA/RA na MinIO'}),
    'N11': (['screens/nor/image19.png'], {
        'screens/nor/image19.png': 'kdm6: wiadomość z raportem walidacji od FB Core Team'}),
})
TODO_HTML = podlisty(TODO_HTML)

# ══════════════════════════════════════════════════════════════════════════
# 7. SCENARIUSZE B1–B4 + PRZEBIEG NOMINALNY (fragmenty)
# ══════════════════════════════════════════════════════════════════════════
FRAG_HAPPY = load_frag('frag7_happyday.html')
FRAG_MASKI = load_frag('frag7_maski.html')
FRAG_HARM = load_frag('frag7_harmonogram.html')
FRAG_WALID = load_frag('frag7_walidacja.html')
FRAG_GLOS = load_frag('process2_glos.html')
FRAG_A = load_frag('process2_a.html')
FRAG_BCD = load_frag('process2_bcd.html')
FRAG_MAIL = load_frag('process2_mail.html')

# kotwice B1–B4 używane w odwołaniach fallbacków
for _b in ('b1', 'b2', 'b3', 'b4'):
    FRAG_HAPPY = FRAG_HAPPY.replace(f'id="hd-{_b}"', f'id="{_b.upper()}" data-h="hd-{_b}"')
FRAG_HAPPY = FRAG_HAPPY.replace('href="#hd-b1"', 'href="#B1"')


def add_section_shots(frag, spec):
    """Dokłada blok na końcu sekcji fragmentu (przed kolejnym nagłówkiem).

    spec: {id_nagłówka: wartość}, gdzie wartość to ([pliki], {plik: podpis}) albo gotowy HTML.
    """
    def block(v):
        return v if isinstance(v, str) else shots(*v)

    parts = re.split(r'(<h[2-6][^>]*>)', frag)
    out, cur = [], None
    for p in parts:
        if p.startswith('<h'):
            if cur and cur in spec:
                out.append(block(spec[cur]))
            m = re.search(r'id="([^"]+)"', p)
            cur = m.group(1) if m else None
        out.append(p)
    if cur and cur in spec:
        out.append(block(spec[cur]))
    missing = [k for k in spec if f'id="{k}"' not in frag]
    assert not missing, f'brak kotwic dla bloków: {missing}'
    return ''.join(out)


# ── stan pulpitu per zdarzenie ────────────────────────────────────────────
# Znaczniki brane wprost z katalogu stanów (staticHints): pokazujemy tylko kombinacje,
# które dla danego kodu realnie występują. Nazwy wierszy muszą zgadzać się z pulpitem.
_S, _F, _E = 'SUCCESS', 'FAILURE', 'EXCEEDED'
EVENT_PULPIT = {
    'hd-6krokow': ('Pulpit po poprawnym przebiegu iteracji', [
        ('FIDx-607', 'GLSK', {'cct': _S, 'ccv': _S}),
        ('FIDx-617', 'CBCORA', {'cct': _S, 'ccv': _S}),
        ('PERUN_IDx', 'Paczka ZIP IDx do Perun', {'min': _S, 'sftp': _S}),
        ('FIDx-710', 'IVA', {'cct': _S, 'ccv': _S, 'min': _S}),
        ('RAP_PERUN_IDx', 'Raporty IDx z Perun', {'sftp': _S}),
        ('PERUN_IDx_ATC', 'Paczka ZIP IDx_ATC do Perun', {'min': _S, 'sftp': _S}),
        ('FIDx-928', 'ATC Based Validation', {'cct': _S, 'ccv': _S}),
        ('FIDx-831', 'AC', {'cct': _S, 'ccv': _S}),
        ('FIDx-921', 'Final Intraday NTC', {'sftp': _S}),
    ], 'Tak wygląda komplet kafelków, gdy iteracja przebiega bez zakłóceń. Każde odstępstwo '
       'od tego obrazu prowadzi do jednego ze scenariuszy poniżej.'),
    'hd-iva-backup': ('Pulpit przy korzystaniu z IVA BACKUP', [
        ('FIDx-710', 'IVA Backup', {'min': _S}),
        ('FIDx-710', 'IVA', {'cct': 'SENTMANUALLY', 'ccv': _S, 'min': 'SENTMANUALLY'}),
    ], 'Wiersz IVA Backup zielony oznacza, że plik zastępczy jest gotowy na MinIO. '
       'Po wysyłce z CCM wiersz IVA przechodzi w status wysłania ręcznego („W").'),
    'hd-erri': ('Pulpit przy ERR-I', [
        ('FIDx-710', 'IVA', {'cct': _S, 'ccv': _S, 'min': _S}),
        ('FIDx-710', 'IVA Backup', {'min': 'ACKNOTRECEIVED'}),
    ], 'IVA dociera normalnie, więc kafelki IVA pozostają zielone. Sygnałem ERR-I jest raport '
       'CCA i lista TS w Perun4V; na pulpicie obserwuj wiersz IVA Backup.'),
    'hd-pf': ('Pulpit przy Process failed', [
        ('FIDx-710', 'IVA', {'cct': 'WARNING', 'ccv': 'WARNING', 'min': 'WARNING'}),
        ('FIDx-710', 'IVA Backup', {'min': _S}),
    ], 'Brak wyniku walidacji zbliża wiersz IVA do TET (kafelki pomarańczowe). '
       'Jeżeli IVA Backup jest zielona, wyślij ją do CCTool.'),
    'B1': ('Pulpit przy braku transferu sFTP', [
        ('PERUN_IDx', 'Paczka ZIP IDx do Perun', {'min': _S, 'sftp': _F}),
    ], 'Paczka jest na MinIO, ale nie przeszła kanałem sFTP do Perun4V: kafelek MinIO zielony, '
       'kafelek sFTP/ZP czerwony.'),
    'B2': ('Pulpit przy pliku o złym rozmiarze', [
        ('FIDx-710', 'IVA', {'cct': 'FILESIZEBAD', 'ccv': 'UNKNOWN', 'min': 'FILESIZEBAD'}),
        ('FIDx-831', 'AC', {'cct': 'FILESIZEBAD', 'ccv': 'ACKNOTRECEIVED'}),
    ], 'Czerwony kafelek z „!" to niepoprawny rozmiar pliku. Rozmiar i próg odczytasz w oknie '
       '<a href="#c6">Informacje</a>.'),
    'B3': ('Pulpit przy braku paczki ZIP', [
        ('PERUN_IDx', 'Paczka ZIP IDx do Perun', {'min': _E, 'sftp': _E}),
        ('FIDx-665', 'Individual Filtered Critical Branches (CB)', {'min': _E}),
    ], 'Czarny kafelek oznacza przekroczony CET bez dostarczenia. Rozwiń agregat '
       '(<a href="#c7">C.7</a>) i sprawdź, której składowej brakuje.'),
    'B4': ('Pulpit po ręcznym uploadzie IVA', [
        ('FIDx-710', 'IVA', {'cct': 'SENTMANUALLY', 'ccv': _S, 'min': 'SENTMANUALLY'}),
    ], 'Po ręcznej wysyłce kafelki przechodzą w ciemnozielony „W", a kolumna CCtool zwalid. '
       'zmienia się na zieloną dopiero po pozytywnym ACK.'),
    'hd-inne': ('Pulpit przy braku ACK', [
        ('FIDx-831', 'AC', {'cct': _S, 'ccv': 'ACKNOTRECEIVED'}),
        ('FIDx-831', 'AC', {'cct': _S, 'ccv': _F}),
        ('FIDx-831', 'AC', {'cct': _E, 'ccv': _E}),
    ], 'Trzy typowe zakończenia po wysyłce: oczekiwanie na ACK („?"), ACK negatywny '
       '(czerwony) i przekroczony CET (czarny).'),
}


# Rozdz. 6 nie miał ani jednego ekranu, choć wszystkie scenariusze mają udokumentowane ujęcia.
HAPPY_SHOTS = {
    'hd-6krokow': (['screens/ccm/ccm-015.png', 'screens/ccm/ccm-071.png', 'screens/ccm/ccm-148.png'], {
        'screens/ccm/ccm-015.png': 'Krok 1: pulpit iteracji śróddziennej z kompletem kafelków statusu',
        'screens/ccm/ccm-071.png': 'Krok 2: rozwinięta paczka ZIP do Perun, nagłówek i składowe zielone',
        'screens/ccm/ccm-148.png': 'Krok 4: IVA z trzema zielonymi kanałami po zakończonej walidacji'}),
    'hd-a': (['screens/ccm/ccm-091.png', 'screens/ccm/ccm-056.png'], {
        'screens/ccm/ccm-091.png': 'IDCC(a): wiersz Individual ATC Validation z menu Informacje',
        'screens/ccm/ccm-056.png': 'IDCC(a): wiersz AC FID1-831 ze statusem wysłania ręcznego'}),
    'hd-iva-backup': (['screens/ccm/ccm-143.png', 'screens/ccm/ccm-144.png', 'screens/bup/image57.png'], {
        'screens/ccm/ccm-143.png': 'Kanały statusu IVA i IVA Backup dla jednej iteracji',
        'screens/ccm/ccm-144.png': 'Menu kontekstowe IVA Backup z opcją Wyślij do CCTool',
        'screens/bup/image57.png': 'Menu kontekstowe wiersza IVA BACKUP: opcja backup walidacji domeny'}),
    'hd-erri': (['screens/bup/image50.png', 'screens/bup/image53.png'], {
        'screens/bup/image50.png': 'ERR-I: obliczenie zakończone błędem, 24 z 25 timestampów failed',
        'screens/bup/image53.png': 'Lista zadań per godzina: jedna godzina Failed, pozostałe Success'}),
    'hd-pf': (['screens/bup/image66.png', 'screens/bup/image52.png'], {
        'screens/bup/image66.png': 'Perun Study/Validation: zadanie zakończone błędem (logi obliczeń)',
        'screens/bup/image52.png': 'Status obliczeń z nieudanymi godzinami i tworzeniem raportów'}),
    'B1': (['screens/bup/image4.png', 'screens/bup/image69.png'], {
        'screens/bup/image4.png': 'Kolumna sFTP paczki do Perun: miejsce, w którym sprawdzasz transfer',
        'screens/bup/image69.png': 'Perun4V: akcja Status z czterema timestampami (F / S / R / Total)'}),
    'B2': (['screens/ccm/ccm-042.png', 'screens/ccm/ccm-093.png', 'screens/ccm/ccm-138.png'], {
        'screens/ccm/ccm-042.png': 'Oznaczenie „!" na kafelku: niepoprawny rozmiar pliku',
        'screens/ccm/ccm-093.png': 'Okno Informacje: za mały rozmiar pliku z porównaniem do progu',
        'screens/ccm/ccm-138.png': 'Menu kontekstowe na pozycji ze statusem błędu rozmiaru'}),
    'B3': (['screens/ccm/ccm-066.png', 'screens/ccm/ccm-068.png', 'screens/ccm/ccm-067.png'], {
        'screens/ccm/ccm-066.png': 'Rozwinięta paczka ZIP: błąd na nagłówku agregatu i na składowej',
        'screens/ccm/ccm-068.png': 'Ta sama paczka ze statusami szarymi: składowe jeszcze nie dotarły',
        'screens/ccm/ccm-067.png': 'Błąd na nagłówku agregatu wskazujący konkretną składową'}),
    'B4': (['screens/bup/image29.png', 'screens/bup/image26.png'], {
        'screens/bup/image29.png': 'Core CC Tool: ręczne wgranie pliku IVA (Manual file upload)',
        'screens/bup/image26.png': 'Message Viewer: potwierdzenie przyjęcia komunikatu po uploadzie'}),
    'hd-inne': (['screens/ccm/ccm-022.png', 'screens/ccm/ccm-023.png', 'screens/ccm/ccm-024.png',
                 'screens/ccm/ccm-045.png'], {
        'screens/ccm/ccm-022.png': 'Dymek „Błąd procesu" na czerwonym kafelku',
        'screens/ccm/ccm-023.png': 'Dymek: brama dla podanej definicji komunikatu nie jest otwarta',
        'screens/ccm/ccm-024.png': 'Dymek: dostarczona wersja nie jest wyższa od zapisanej',
        'screens/ccm/ccm-045.png': 'Dymek: oczekiwanie na potwierdzenie ACK'}),
}
# każda sekcja dostaje najpierw stan pulpitu, potem ekrany z CCM
FRAG_HAPPY = add_section_shots(FRAG_HAPPY, {
    k: (pulpit_event(*EVENT_PULPIT[k]) if k in EVENT_PULPIT else '')
       + (shots(*HAPPY_SHOTS[k]) if k in HAPPY_SHOTS else '')
    for k in dict.fromkeys(list(EVENT_PULPIT) + list(HAPPY_SHOTS))})

# podział fragmentu: przebieg poprawny idzie do części „Przebieg normalny",
# tryby zastępcze i scenariusze awaryjne do części „Procedury awaryjne"
_cut = FRAG_HAPPY.find('<h4 id="hd-iva-backup"')
assert _cut > 0, 'nie znaleziono granicy przebieg/awarie we fragmencie happyday'
FRAG_NOMINAL, FRAG_AWARIE = FRAG_HAPPY[:_cut], FRAG_HAPPY[_cut:]


BPD_ETYKIETY = ['Ścieżka', 'Bramki', 'Fallbacki', 'Fallback opóźnienia okna', 'Fallback',
                'Deadline 1', 'Uwaga', 'Harmonogram', 'Współodpowiedzialność PSE',
                'Współodpowiedzialność', 'Opóźnienia', 'Różnice', 'Wejście PSE']
# etykiety ze źródła bywają skrótowe; w dokumencie mają brzmieć jednolicie
BPD_NAZWY = {'Deadline 1': 'Terminy', 'Fallback opóźnienia okna': 'Fallback opóźnienia',
             'Współodpowiedzialność PSE': 'Współodpowiedzialność'}


def bpd_punkty(frag):
    """Opis kroku BPD: zdanie wiodące + punkty z etykietami zamiast jednego bloku prozy.

    Rozcinamy wyłącznie na znanych etykietach, więc treść merytoryczna zostaje bez zmian.
    """
    etykiety = '|'.join(re.escape(e) for e in BPD_ETYKIETY)

    def repl(m):
        inner = re.sub(r'\s(TET \d{1,2}:\d{2}, CET \d{1,2}:\d{2})', r' Bramki: \1', m.group(1))
        czesci = re.split(rf'(?:^|[.;]\s+|\s)({etykiety})\s*:\s*', inner)
        if len(czesci) < 3:
            return m.group(0)
        def zdanie(t):
            t = t.strip().rstrip(';,')
            return t if not t or t.endswith(('.', ':', '>')) else t + '.'

        lead = zdanie(czesci[0])
        punkty = ''.join(f'\n<li><b>{BPD_NAZWY.get(czesci[i], czesci[i])}:</b> '
                         f'{zdanie(czesci[i + 1])}</li>'
                         for i in range(1, len(czesci) - 1, 2))
        lead = f'<p>{lead}</p>' if lead else ''
        return f'{lead}<ul class="kv">{punkty}\n</ul>'

    return re.sub(r'<p>(.*?)</p>', repl, frag, flags=re.S)


V52 = (ROOT / 'PROCEDURA_IDCC_TSO_v5_2.html').read_text(encoding='utf-8')
# odesłania procedury v5.2 do jej własnych rozdziałów → kotwice w tym dokumencie
V52_LINKI = {'#r02': '#R09', '#r03': '#R10', '#r01': '#R01'}


def v52_slice(od, do):
    """Wytnij fragment procedury v5.2 (od nagłówka z id=od do nagłówka z id=do) i oczyść.

    Dokument ma być kompletny, więc treść przepisujemy tutaj zamiast odsyłać czytelnika
    do pliku źródłowego. Kotwice dostają przedrostek v52-, żeby nie kolidowały z naszymi.
    """
    i = V52.find(f'id="{od}"')
    j = V52.find(f'id="{do}"')
    assert i > 0 and j > i, f'brak fragmentu v5.2: {od} → {do}'
    seg = V52[V52.rfind('<h', 0, i):V52.rfind('<h', 0, j)]
    seg = re.sub(r'id="([^"]+)"', lambda m: f'id="v52-{m.group(1)}"', seg)
    seg = re.sub(r'href="(#[^"]+)"', lambda m: f'href="{V52_LINKI.get(m.group(1), m.group(1))}"', seg)
    # obniżenie poziomów: rozdział v5.2 staje się podrozdziałem tutaj (od najgłębszego)
    for stary, nowy in (('h4', 'h5'), ('h3', 'h4'), ('h2', 'h3')):
        seg = re.sub(f'<{stary}([^>]*)>', f'<{nowy}\\1>', seg).replace(f'</{stary}>', f'</{nowy}>')
    # numeracja rozdziałów v5.2 („6.2.", „7M.7.") myli się z numeracją tego dokumentu
    seg = re.sub(r'(<h[3-5][^>]*>)\s*\d+[A-Z]?[\d.]*\.\s*', r'\1', seg)
    seg = seg.replace('rozdział 9', 'rozdział ryzyk')
    # w źródle v5.2 zostały nieprzetworzone wyróżnienia markdownu wewnątrz komórek tabeli
    seg = re.sub(r'\*\*([^*<>\n]{2,80})\*\*', r'<strong>\1</strong>', seg)
    return seg


def strip_head(frag):
    """Zdejmij pierwszy nagłówek fragmentu; jego id przejmuje nagłówek rozdziału."""
    return re.sub(r'^\s*<h[1-6][^>]*>.*?</h[1-6]>\s*', '', frag, count=1, flags=re.S)


# kolor tła kafelka w dokumentach źródłowych (styl inline) + znak na kafelku → enum statusu
KOLOR2ENUM = {
    ('#00B050', ''): 'SUCCESS', ('#00B050', 'R'): 'FORCEDSUCCESS',
    ('#2E7D32', 'W'): 'SENTMANUALLY', ('#1B5E20', 'W↑CET'): 'SENTMANUALLYAFTERCET',
    ('#7030A0', ''): 'CONN_AFTER_CET', ('#ED7D31', ''): 'WARNING',
    ('#C00000', ''): 'FAILURE', ('#C00000', '!'): 'FILESIZEBAD', ('#C00000', '?'): 'ACKNOTRECEIVED',
    ('#000000', ''): 'EXCEEDED', ('#BFBFBF', ''): 'UNKNOWN', ('#FFFFFF', ''): 'UNKNOWN',
}


def kafelki_inline(t):
    """Kafelki rysowane stylem inline w dokumentach źródłowych → obrazy kafelków z img_ccm."""
    def rep(m):
        styl_, znak = m.group(1), m.group(2).strip()
        kolor = re.search(r'background:\s*(#[0-9A-Fa-f]{6})', styl_)
        enum = KOLOR2ENUM.get((kolor.group(1).upper() if kolor else '', znak))
        return tile_only(enum) if enum else m.group(0)

    return re.sub(r'<span class="tt"[^>]*style="([^"]*)"[^>]*>(.*?)</span>', rep, t)


def obsluga_punktu():
    """Procedura skrócona obsługi punktu (Procedura_obslugi_punkt_IDCC.html).

    Karta na stanowisko: cykl obsługi, kolor kafelka → działanie, reguły kluczowe.
    Kafelki rysowane w źródle stylem inline zamieniamy na te same obrazy, co w całym
    dokumencie; box „Odniesienia" znika, bo wszystkie cele są już w tym pliku."""
    t = (ROOT / 'Procedura_obslugi_punkt_IDCC.html').read_text(encoding='utf-8')
    t = t[t.index('<body'):]
    t = re.sub(r'^.*?<div class="topbar">.*?</div>\s*</div>\s*', '', t, count=1, flags=re.S)
    t = re.sub(r'</body>.*$', '', t, flags=re.S)
    t = re.sub(r'<div class="box"><h2>Odniesienia</h2>.*?</div>\s*$', '', t, flags=re.S)
    t = kafelki_inline(t)
    t = t.replace('<div class="box">', '').replace('</div>', '')
    t = re.sub(r'<h2>(.*?)</h2>', r'<h4 class="opis-h">\1</h4>', t)
    t = t.replace('<table>', '<table class="ref punkt">')
    t = t.replace('<div class="warn">', '<p class="note warn">')
    # zdania, w których po myślniku stoi już dwukropek: nodash() dałby „TET: czujność: sprawdź"
    t = t.replace('Zbliża się TET — czujność:', 'Zbliża się TET. Czujność:')
    t = t.replace('KRYTYCZNE — minął CET:', 'KRYTYCZNE. Minął CET:')
    t = re.sub(r'<a href="Procedura_KreatorIDCF_GLSK_CBCORA\.html">', '<a href="#kreator">', t)
    t = re.sub(r'<a href="[^"]*\.html[^"]*">', '<a href="#top">', t)
    t = t.replace('zgłoś (CIZ/WPO/PSE-I) + telefon RCC',
                  'zgłoś (CIZ/WPO/PSE-I) + <a href="#kontakty">telefon RCC</a>')
    t = t.replace('Zgłaszanie: CIZ, WPO, PSE-I.',
                  'Zgłaszanie: CIZ, WPO, PSE-I (<a href="#kontakty">numery</a>).')
    return t


def opisy_plikow():
    """Opisy plików per unikalny typ, pogrupowane profilem pulpitu (Opisy_plikow_IDCC.html).

    Tabele wchodzą w całości; odsyłacze do plików zewnętrznych zamieniamy na kotwice
    wewnętrzne, żeby dokument pozostał samowystarczalny."""
    t = (ROOT / 'Opisy_plikow_IDCC.html').read_text(encoding='utf-8')
    t = t[t.index('<body'):]
    t = re.sub(r'^.*?</div>\s*', '', t, count=1, flags=re.S)        # topbar z tytułem
    t = re.sub(r'</body>.*$', '', t, flags=re.S)
    t = re.sub(r'<div class="box">|</div>', '', t)
    t = re.sub(r'<h2>([A-E])\.\s*', r'<h4 class="opis-h">', t)      # litery grup zbędne
    t = t.replace('</h2>', '</h4>')
    # popupy przykładów → karta kodu w katalogu stanów; Inwentarz → definicja narzędzia
    t = re.sub(r'<a href="Przyklady_FID[^"]*_popup\.html">([A-Za-z0-9_\-]+)</a>',
               lambda m: f'<a href="#st-{re.sub(r"[^A-Za-z0-9]+", "-", m.group(1))}">{m.group(1)}</a>', t)
    t = re.sub(r'<a href="Inwentarz_IDCC\.html#(N\d+)">', r'<a href="#\1">', t)
    t = re.sub(r'<a href="Inwentarz_IDCC\.html[^"]*">', '<a href="#narzedzia">', t)

    # kody bez popupu też mają swoją kartę w katalogu stanów; podlinkuj każdy istniejący
    def _kod(m):
        kod = m.group(1)
        if kod in UHINTS:
            return f'<td class="kod"><a href="#st-{re.sub(r"[^A-Za-z0-9]+", "-", kod)}">{kod}</a></td>'
        return m.group(0)

    t = re.sub(r'<td class="kod">([A-Za-z0-9_\-]+)</td>', _kod, t)
    t = t.replace('patrz <code>book.xlsx</code>', 'patrz tabele bramek przy fazach')
    t = t.replace('z pulpitu (book.xlsx)', 'z pulpitu')
    t = t.replace('<table>', '<table class="ref opisy">')
    t = t.replace('<div class="note">', '<p class="note">').replace('</div>', '</p>')
    return t


def _sig_obrazu(zrodlo):
    """Rozmiar + miniatura 16×16 w skali szarości: podpis treści obrazu."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(zrodlo) if isinstance(zrodlo, bytes) else zrodlo)
    return im.size, im.convert('L').resize((16, 16)).tobytes()


def _indeks_ekranow(katalog):
    idx = {}
    for f in sorted((ROOT / 'screens' / katalog).iterdir()):
        if f.suffix.lower() == '.png':
            idx[f'screens/{katalog}/{f.name}'] = _sig_obrazu(f)
    return idx


def dopasuj_ekran(blob, idx):
    """Obraz osadzony w dokumencie → plik ekranu w repozytorium, po zawartości.

    Ekrany zostały wycięte z tych samych dokumentów, więc dopasowanie jest dokładne
    (odległość 0). MD5 nie działa, bo PDF przechowuje obrazy przekodowane."""
    try:
        rozm, s = _sig_obrazu(blob)
    except Exception:
        return None
    best, bd = None, 10 ** 9
    for p, (r2, s2) in idx.items():
        if abs(r2[0] - rozm[0]) > 3 or abs(r2[1] - rozm[1]) > 3:
            continue
        dist = sum((a - b) ** 2 for a, b in zip(s, s2))
        if dist < bd:
            best, bd = p, dist
    return best if best is not None and bd < 2000 else None


def tabela_html(dane):
    """Wiersze wyciągnięte z dokumentu → tabela w stylu dokumentu (pierwszy wiersz = nagłówek)."""
    wiersze = [[(c or '').replace('\n', ' ').strip() for c in r] for r in dane if any(r)]
    if not wiersze:
        return ''
    gl = ''.join(f'<th>{esc(c)}</th>' for c in wiersze[0])
    tr = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in r) + '</tr>' for r in wiersze[1:])
    return f'<table class="ref"><thead><tr>{gl}</tr></thead><tbody>{tr}</tbody></table>'


def instrukcja_ccm():
    """Instrukcja użytkownika CCM (PDF, 50 stron) przepisana do procedury.

    Dokument ma być kompletny, a instrukcja jest źródłem rozstrzygającym dla obsługi
    aplikacji: komunikaty walidacyjne, wyjątki ACK, powiadomienia, wysyłka po CET.
    Bloki bierzemy w kolejności czytania, więc ekran stoi tam, gdzie stoi w oryginale.
    Poziom nagłówka wynika z rozmiaru czcionki, podpis „Rysunek N" (9 pt) trafia do
    figcaption zamiast do treści."""
    import fitz

    doc = fitz.open(ROOT / 'CCM_Instrukcja_Użytkownika_Dyspozytora_ID (2).pdf')
    idx = _indeks_ekranow('ccm')
    # „Cel i zakres dokumentu" pada dwa razy: w spisie treści i w treści. Bierzemy drugie.
    strony = [i for i in range(len(doc)) if 'Cel i zakres dokumentu' in doc[i].get_text()]
    start = strony[-1] if strony else 4

    out, punkty, akapit, ostatni_obraz, ikony = [], [], [], None, []

    def zamknij_liste():
        if punkty:
            out.append('<ul>' + ''.join(f'<li>{esc(p)}</li>' for p in punkty) + '</ul>')
            punkty.clear()

    def zamknij_akapit():
        if akapit:
            zamknij_liste()
            out.append(f'<p>{esc(" ".join(akapit))}</p>')
            akapit.clear()

    def zamknij_ikony():
        if ikony:
            out.append(iconstrip(ikony))
            ikony.clear()

    for pno in range(start, len(doc)):
        pg = doc[pno]
        # tabele (m.in. kody błędów walidacyjnych) renderujemy jako tabele, nie ciąg akapitów
        tabele = [(t.bbox, t.extract()) for t in pg.find_tables().tables]
        bloki = [(bb, ('tab', dane)) for bb, dane in tabele]
        for b in pg.get_text('dict')['blocks']:
            if not any(bb[0] - 2 <= b['bbox'][0] and b['bbox'][2] <= bb[2] + 2
                       and bb[1] - 2 <= b['bbox'][1] and b['bbox'][3] <= bb[3] + 2
                       for bb, _ in tabele):
                bloki.append((b['bbox'], ('blok', b)))
        bloki = [x for _, x in sorted(bloki, key=lambda p: (round(p[0][1]), p[0][0]))]
        for rodzaj, b in bloki:
            if rodzaj == 'tab':
                zamknij_akapit(), zamknij_ikony()
                out.append(tabela_html(b))
                continue
            if b['type'] == 1:
                zamknij_akapit()
                plik = dopasuj_ekran(b['image'], idx)
                if not plik or plik not in BYFILE:
                    continue
                if is_micro(BYFILE[plik]):
                    ikony.append(plik)            # wycinek ikony: rozmiar rzeczywisty w pasku
                    continue
                zamknij_ikony()
                ostatni_obraz = plik
                out.append(shot(plik))
                continue

            linie = []
            for l in b['lines']:
                txt = ''.join(s['text'] for s in l['spans']).strip()
                if txt:
                    sp = l['spans'][0]
                    linie.append((sp['size'], bool(sp['flags'] & 16), txt))
            if not linie:
                continue

            # podrozdział bywa w środku bloku razem z akapitem obok („Walidacje wysyłanych
            # plików…"), więc blok tniemy na odcinki: linie nagłówkowe kontra reszta
            odcinki, biezacy = [], []
            for l in linie:
                naglowek = l[0] >= 13 and l[1] and len(l[2]) < 95
                if naglowek:
                    if biezacy:
                        odcinki.append((False, biezacy))
                        biezacy = []
                    odcinki.append((True, [l]))
                else:
                    biezacy.append(l)
            if biezacy:
                odcinki.append((False, biezacy))

            for naglowek, grupa in odcinki[:-1]:
                tyt = re.sub(r'\s+', ' ', ' '.join(t for _, _, t in grupa)).strip()
                if not tyt:
                    continue
                if naglowek:
                    zamknij_akapit(), zamknij_ikony()
                    out.append(f'<h5>{esc(tyt)}</h5>')
                else:
                    zamknij_ikony()
                    akapit.append(tyt)
                    zamknij_akapit()
            linie = odcinki[-1][1] if odcinki else []
            if not linie:
                continue

            rozmiar = max(s for s, _, _ in linie)
            pogrubione = all(bo for _, bo, _ in linie)
            tekst = ' '.join(t for _, _, t in linie)
            tekst = re.sub(r'\s+', ' ', tekst).strip()

            if re.fullmatch(r'\d{1,3}', tekst):        # numer strony
                continue
            if rozmiar <= 9.5 and tekst.startswith('Rysunek'):
                podpis = re.sub(r'^Rysunek\s*\d+\s*:?\s*', '', tekst)
                if ostatni_obraz and podpis:           # podpis z instrukcji przed opisem z manifestu
                    out[-1] = out[-1].replace('<figcaption>', f'<figcaption>{esc(podpis)}. ')
                ostatni_obraz = None
                continue
            if tekst in ('•', '-') or rozmiar < 11:
                continue
            # 18/24/28 pt to rozdziały instrukcji, 13,6/14 pt pogrubione to podrozdziały;
            # tekst 12 pt bywa pogrubiony w środku zdania, więc nie tworzy nagłówka
            if rozmiar >= 17:
                zamknij_akapit(), zamknij_ikony()
                out.append(f'<h4 class="ccm-h">{esc(tekst)}</h4>')
                continue
            if rozmiar >= 13 and pogrubione and len(tekst) < 95:
                zamknij_akapit(), zamknij_ikony()
                out.append(f'<h5>{esc(tekst)}</h5>')
                continue
            zamknij_ikony()
            if tekst.startswith('•'):
                zamknij_akapit()
                punkty.append(tekst.lstrip('• ').strip())
                continue
            zamknij_liste()
            akapit.append(tekst)
        zamknij_akapit()
    zamknij_akapit(), zamknij_liste(), zamknij_ikony()
    doc.close()
    return '\n'.join(x for x in out if x)


def ryzyka_per_aplikacja():
    """Skorowidz ryzyk według aplikacji (Ryzyka_per_aplikacja_IDCC.md).

    Druga oś nawigacji po ryzykach: dyspozytor wie, które narzędzie odmówiło współpracy,
    i szuka reakcji od tej strony. Karty R01–R29 pozostają osią pierwszą (per zdarzenie).
    Kotwice własne dokumentu dostają przedrostek `ra-`, bo część z nich (`kreator`)
    zajęta jest przez rozdział procedury."""
    t = (ROOT / 'Ryzyka_per_aplikacja_IDCC.md').read_text(encoding='utf-8')
    t = t[t.index('## Spis treści'):]
    t = t.replace('## Spis treści', '### Spis aplikacji')
    h = md2html(t)
    # numer aplikacji z tytułu zdejmujemy, ale sam znacznik zamieniamy zawsze: nagłówek bez
    # numeru („Podsumowanie agregacji") zostawał jako <h1> przy zamkniętym </h4>, co dawało
    # drugi h1 w dokumencie i psuło konspekt
    h = re.sub(r'<h1[^>]*>\s*(?:\d+\.\s*)?', '<h4 class="risk-h">', h).replace('</h1>', '</h4>')
    h = h.replace('<h3', '<h5').replace('</h3>', '</h5>')          # nagłówki kart ryzyk
    h = h.replace('<h2', '<h5').replace('</h2>', '</h5>')
    # najpierw kotwice własne: na tym etapie każdy goły `#…` jest odsyłaczem wewnątrz fragmentu,
    # bo odesłania na zewnątrz mają jeszcze przedrostek pliku (Inwentarz_IDCC.md#…)
    h = re.sub(r'<a id="([^"]+)"></a>', r'<a id="ra-\1"></a>', h)
    h = re.sub(r'<h5>([A-Za-z0-9]+-R\d+)\b',
               lambda m: f'<h5 id="ra-{m.group(1)}">{m.group(1)}', h)
    h = re.sub(r'href="#([A-Za-z][\w.\-]*)"', r'href="#ra-\1"', h)
    h = h.replace('Inwentarz_IDCC.md#risks', '#ack').replace('Inwentarz_IDCC.md#todo', '#todo')
    h = re.sub(r'<a href="Inwentarz_IDCC\.md#(N\d+)">', r'<a href="#\1">', h)
    h = re.sub(r'<a href="Karta_ryzyk_IDCC\.md#([PU]\d+)">', r'<a href="#\1">', h)
    h = re.sub(r'<a href="Inwentarz_IDCC\.md[^"]*">', '<a href="#narzedzia">', h)
    h = re.sub(r'<a href="Karta_ryzyk_IDCC\.md[^"]*">', '<a href="#rkarty">', h)
    h = h.replace('HTML §9', 'Procedura v5.2 §9')                  # odesłanie proweniencyjne
    return podlisty(h)


def przyklady_md(nazwa):
    """Katalog stanów pojedynczego pliku IDCC(a) z pliku Przyklady_*.md.

    Dokument ma być kompletny, więc katalog wchodzi w całości zamiast odesłania do pliku.
    """
    t = (ROOT / nazwa).read_text(encoding='utf-8')
    t = t.split('\n', 1)[1]                                   # tytuł zastąpi nagłówek rozdziału
    h = markdown.markdown(t, extensions=['tables', 'sane_lists'])
    h = h.replace('Karta_ryzyk_IDCC.md#', '#').replace('Ryzyka_pelna_baza_IDCC.html#', '#')
    h = h.replace('Ryzyka_pelna_baza_IDCC.html', '#rkarty')
    h = re.sub(r'<a href="Inwentarz_IDCC\.md[^"]*">', '<a href="#narzedzia">', h)
    h = re.sub(r'<h1[^>]*>(.*?)</h1>', r'<h4>\1</h4>', h, flags=re.S)
    h = re.sub(r'<h2[^>]*>(.*?)</h2>', r'<h5>\1</h5>', h, flags=re.S)
    h = re.sub(r'<h3[^>]*>(.*?)</h3>', r'<h6>\1</h6>', h, flags=re.S)
    return podlisty(h)


V52_IVA = v52_slice('s5iva', 's5atc')
V52_ATC = v52_slice('s5atc', 's6')
V52_BACKUP = v52_slice('s6', 's7')
V52_SCEN = v52_slice('s7m7', 's7m8')
OPISY_PLIKOW = opisy_plikow()
OBSLUGA_PUNKTU = obsluga_punktu()
RYZYKA_APP = ryzyka_per_aplikacja()
INSTRUKCJA_CCM = instrukcja_ccm()
PRZYKLADY_831 = przyklady_md('Przyklady_FID1-831.md')
PRZYKLADY_921 = przyklady_md('Przyklady_FID1-921.md')
LICZBA_921 = PRZYKLADY_921.count('<h5>Stan ')


def _mapa_obrazow():
    """Hash pliku → ścieżka ekranu w repozytorium (ekrany pochodzą z tych samych .docx)."""
    mapa = {}
    for f in sorted(BYFILE):
        p = ROOT / f
        if p.exists():
            mapa.setdefault(hashlib.md5(p.read_bytes()).hexdigest(), f)
    return mapa


HASH2SHOT = _mapa_obrazow()


def slug(tekst, uzyte):
    """Kotwica z tytułu: bez diakrytyków, małe litery, unikalna w obrębie dokumentu."""
    s = tekst.lower().translate(str.maketrans('ąćęłńóśźż', 'acelnoszz'))
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:52] or 'p'
    n, kandydat = 1, s
    while kandydat in uzyte:
        n += 1
        kandydat = f'{s}-{n}'
    uzyte.add(kandydat)
    return kandydat


def docx_html(nazwa, prefiks, spis=None):
    """Przepisz procedurę źródłową z .docx na HTML: nagłówki, listy, tabele i ekrany.

    Obrazy z dokumentu Word rozpoznajemy po skrócie MD5 i podmieniamy na ekrany
    z repozytorium, żeby miały te same podpisy co reszta dokumentu.

    Nagłówki dostają kotwice `prefiks-tytuł`, żeby dało się linkować do pojedynczego
    scenariusza (np. ze skorowidza awaryjnego). Poziomy Worda 1–3 mapujemy na h4–h6,
    głębsze na akapit `p.podkrok` — HTML kończy się na h6, a scalanie poziomów zrównywało
    kroki rozwiązania ze scenariuszami. Struktura trafia do `spis`: (poziom, tytuł, kotwica).
    """
    uzyte_kotwice = set()
    d = docx.Document(str(ROOT / nazwa))
    ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
          'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
    out, lista, oczekuje = [], [], None

    def zamknij_liste():
        if lista:
            out.append('<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in lista) + '</ul>')
            lista.clear()

    def obrazy(par):
        pliki = []
        for blip in par._p.findall('.//a:blip', ns):
            rid = blip.get(f'{{{ns["r"]}}}embed')
            if not rid:
                continue
            try:
                blob = d.part.related_parts[rid].blob
            except KeyError:
                continue
            f = HASH2SHOT.get(hashlib.md5(blob).hexdigest())
            if f:
                pliki.append(f)
        return pliki

    for el in d.element.body:
        tag = el.tag.split('}')[-1]
        if tag == 'tbl':
            zamknij_liste()
            tab = next(t for t in d.tables if t._tbl is el)
            wiersze = []
            for i, r in enumerate(tab.rows):
                cel = 'th' if i == 0 else 'td'
                wiersze.append('<tr>' + ''.join(f'<{cel}>{esc(c.text.strip())}</{cel}>'
                                                for c in r.cells) + '</tr>')
            out.append(f'<table class="ref">{"".join(wiersze)}</table>')
            continue
        if tag != 'p':
            continue
        par = next((p for p in d.paragraphs if p._p is el), None)
        if par is None:
            continue
        styl_p, tekst = par.style.name, par.text.strip()
        pliki = obrazy(par)
        if pliki:
            zamknij_liste()
            oczekuje = pliki                       # podpis może stać w kolejnym akapicie
            continue
        if oczekuje:
            podpis = tekst if styl_p == 'Caption' and tekst else ''
            out.append(''.join(shot(f, f'{podpis}. {BYFILE[f].get("caption", "")}'.lstrip('. ')
                                    if podpis else None) for f in oczekuje))
            oczekuje = None
            if podpis:
                continue
        if not tekst:
            continue
        if styl_p.startswith('Heading'):
            zamknij_liste()
            ostatni = styl_p.split()[-1]
            wlvl = int(ostatni) if ostatni.isdigit() else 2
            kotwica = f'{prefiks}-{slug(tekst, uzyte_kotwice)}'
            if spis is not None:
                spis.append((wlvl, tekst, kotwica))
            if wlvl <= 3:
                out.append(f'<h{wlvl + 3} id="{kotwica}">{esc(tekst)}</h{wlvl + 3}>')
            else:   # poniżej h6 nie ma już nagłówków: krok rozwiązania jako akapit z etykietą
                out.append(f'<p class="podkrok" id="{kotwica}">{esc(tekst)}</p>')
        elif styl_p == 'List Paragraph' or re.match(r'^[A-Z]?\d{2,4}[\w/_.]*\s*[–\-]\s+\S', tekst):
            # wyliczenia plików („F109 – Merged CGM") bywają zwykłymi akapitami: robimy z nich listę
            lista.append(tekst)
        elif styl_p == 'Caption':
            zamknij_liste()
            out.append(f'<p class="note">{esc(tekst)}</p>')
        else:
            zamknij_liste()
            out.append(f'<p>{esc(tekst)}</p>')
    zamknij_liste()
    if oczekuje:
        out.append(''.join(shot(f) for f in oczekuje))
    return '\n'.join(out)


def _norm_txt(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip().lower()


def tabela_ryzyk(h):
    """Numer ryzyka → tytuł, z tabel o nagłówku „# | Ryzyka" (bywa ich w dokumencie kilka)."""
    numery = {}
    for tab in re.findall(r'<table[^>]*>.*?</table>', h, re.S):
        wiersze = re.findall(r'<tr[^>]*>(.*?)</tr>', tab, re.S)
        naglowek = [_norm_txt(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', wiersze[0], re.S)]
        if naglowek[:1] != ['#'] or not any('ryzyk' in c for c in naglowek[1:]):
            continue        # np. „# | Process | Narzędzie" też ma numery w pierwszej kolumnie
        for w in wiersze[1:]:
            kom = [_norm_txt(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', w, re.S)]
            if len(kom) >= 2 and re.fullmatch(r'\d+(?:\.\d+)?', kom[0]):
                numery.setdefault(kom[0], kom[1])
    return numery


def kotwice_ryzyk(h, prefix, zapas=None):
    """Kotwice na sekcjach ryzyk transkrypcji i działające odwołania „Ryzyko N".

    Procedury NOR_03 i BUP_03 odsyłają do opisów ryzyk 26 razy („postępuj zgodnie
    z opisem w Ryzyko 3"), a rozdział ma 130 stron druku, więc bez linku takie
    odesłanie oznacza przewijanie na oślep. Numery bierzemy z tabeli ryzyk danego
    dokumentu, a tytuły z tej tabeli pokrywają się co do znaku z nagłówkami sekcji,
    bo pochodzą z tego samego pliku Worda.

    NOR_03 wymienia te same 34 ryzyka co BUP_03 (numeracja i tytuły zgodne co do
    znaku), ale opisuje je tylko BUP_03. Dlatego odwołania bez własnej sekcji
    kierujemy do `zapas`, i tylko wtedy, gdy tytuł pod tym numerem się zgadza.
    """
    norm = _norm_txt
    numery = tabela_ryzyk(h)
    if not numery:
        return h, 0, 0, {}

    tyt2id = {t: f'{prefix}-r{n.replace(".", "-")}' for n, t in numery.items()}
    zakotwiczone = set()

    def anchor(m):
        tag, atryb, tresc = m.group(1), m.group(2), m.group(3)
        cel = tyt2id.get(norm(tresc))
        if not cel or cel in zakotwiczone:
            return m.group(0)
        zakotwiczone.add(cel)
        if 'id="' in atryb:
            # nagłówek ma już kotwicę z tytułu (docx_html, skorowidz awarii FBA). Drugi atrybut
            # id byłby niepoprawny, a obie numeracje są w użyciu: „Ryzyko N" z transkrypcji
            # i objaw ze skorowidza. Numer ryzyka dostaje więc własną kotwicę przed nagłówkiem.
            return f'<a id="{cel}"></a>{m.group(0)}'
        return f'<{tag}{atryb} id="{cel}">{tresc}</{tag}>'

    # nagłówek bywa już z atrybutami, więc wzorzec musi je przepuścić — inaczej żadne
    # z 34 ryzyk nie dostałoby kotwicy i 97 odwołań „Ryzyko N" przestałoby działać po cichu
    h = re.sub(r'<(h[3-6])([^>]*)>(.*?)</\1>', anchor, h, flags=re.S)
    # ryzyka podnumerowane (4.1, 4.2) stoją w źródle na poziomie Worda 4–5, a te renderujemy
    # jako p.podkrok, bo HTML kończy się na h6. Bez tego przebiegu tracą kotwice i odwołania.
    h = re.sub(r'<(p)([^>]*class="podkrok"[^>]*)>(.*?)</\1>', anchor, h, flags=re.S)
    n_kotwic = len(zakotwiczone)

    def cel_dla(num):
        cel = f'{prefix}-r{num.replace(".", "-")}'
        if cel in zakotwiczone:
            return cel
        if zapas and num in zapas and zapas[num][1] == numery.get(num):
            return zapas[num][0]        # opis tego ryzyka stoi w drugim dokumencie
        return None

    n_link = 0

    def linkuj(t):
        nonlocal n_link

        def sub(m):
            nonlocal n_link
            cel = cel_dla(m.group(2))
            if not cel:
                return m.group(0)
            n_link += 1
            # linkujemy całą frazę, nie samą cyfrę: większy cel kliknięcia, a przy okazji
            # treść linku nie jest liczbą, którą fix_refs() bierze za odesłanie do rozdziału
            return f'<a href="#{cel}">{m.group(1)} {m.group(2)}</a>'
        return re.sub(r'\b(Ryzyk[a-zć]*)\s+(\d+(?:\.\d+)?)\b', sub, t)

    h = on_plain_text(h, linkuj)

    # tabela ryzyk staje się spisem treści rozdziału: tytuł prowadzi do sekcji.
    # Podmiana tylko wewnątrz tabel ryzyk — wzorzec „<td>liczba</td><td>tekst</td>" pasuje
    # też do wykazu plików i kroków procesu, a tam numer nie oznacza ryzyka.
    def tytul_w_tabeli(m):
        nonlocal n_link
        cel = cel_dla(norm(m.group(1)))
        # w NOR_03 kolumna obok numeru bywa kolejnym numerem („4" / „4.1"), a nie tytułem
        if not cel or norm(m.group(2)) != numery.get(norm(m.group(1))):
            return m.group(0)
        n_link += 1
        return f'<td>{m.group(1)}</td><td><a href="#{cel}">{m.group(2)}</a></td>'

    def w_tabeli_ryzyk(m):
        tab = m.group(0)
        wiersze = re.findall(r'<tr[^>]*>(.*?)</tr>', tab, re.S)
        naglowek = [norm(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', wiersze[0], re.S)]
        if naglowek[:1] != ['#'] or not any('ryzyk' in c for c in naglowek[1:]):
            return tab
        return re.sub(r'<td>(\d+(?:\.\d+)?)</td>\s*<td>([^<]*)</td>', tytul_w_tabeli, tab)

    h = re.sub(r'<table[^>]*>.*?</table>', w_tabeli_ryzyk, h, flags=re.S)
    # mapa dla drugiego dokumentu: numer → (kotwica, tytuł)
    mapa = {n: (f'{prefix}-r{n.replace(".", "-")}', t) for n, t in numery.items()
            if f'{prefix}-r{n.replace(".", "-")}' in zakotwiczone}
    return h, n_kotwic, n_link, mapa


def kreator_idcf():
    """Procedura ręcznej generacji GLSK/CBCORA/RA w KreatorIDCF, przepisana z osobnego pliku."""
    t = (ROOT / 'Procedura_KreatorIDCF_GLSK_CBCORA.html').read_text(encoding='utf-8')
    t = t[t.find('<body'):]
    t = re.sub(r'(?is)</?(html|head|body|style|script)[^>]*>.*?(?=<)', '', t, count=0)
    t = re.sub(r'(?is)<(style|script)[^>]*>.*?</\1>', '', t)
    t = re.sub(r'(?is)</?(html|head|body)[^>]*>', '', t)
    t = re.sub(r'<h1[^>]*>.*?</h1>', '', t, flags=re.S)          # tytuł daje nagłówek rozdziału
    t = re.sub(r'<h([234])([^>]*)>', lambda m: f'<h{int(m.group(1)) + 1}{m.group(2)}>', t)
    for st in ('h4', 'h3', 'h2'):
        t = t.replace(f'</{st}>', f'</h{int(st[1]) + 1}>')
    # klasy dokumentu źródłowego zdejmujemy PRZED wstawieniem ekranów, inaczej zabierają
    # figurom klasę „shot" i szeroki zrzut rozpycha stronę zamiast przewijać się w ramce
    t = re.sub(r'class="[^"]*"', '', t)
    # ekrany procedury renderujemy jak wszystkie inne: podpis z manifestu, ale dopasowane
    # do kolumny (siedzą wewnątrz <li>, patrz komentarz przy figure.shot.fit w CSS)
    t = re.sub(r'<img[^>]*src="([^"]+)"[^>]*>',
               lambda m: shot(m.group(1), cls='shot fit') or '', t)
    return t


KREATOR_HTML = kreator_idcf()
NOR_SPIS, BUP_SPIS = [], []
NOR_HTML = docx_html('FBA_TSO_NOR_03 - Walidacja domeny FBA_v0.21.docx', 'nor03', NOR_SPIS)
BUP_HTML = docx_html('FBA_TSO_BUP_03 - Walidacja domeny FBA_v0.31.docx', 'bup03', BUP_SPIS)
# BUP_03 opisuje ryzyka, NOR_03 tylko je wymienia, więc najpierw powstają kotwice w BUP
BUP_HTML, _bup_a, _bup_l, _bup_map = kotwice_ryzyk(BUP_HTML, 'bup')
NOR_HTML, _nor_a, _nor_l, _ = kotwice_ryzyk(NOR_HTML, 'nor', zapas=_bup_map)

def scenariusze_bup():
    """Scenariusze awaryjne z BUP_03: nagłówki poziomu 3 w sekcji „Ryzyka".

    Wcześniejsze poziomy to wstęp i przegląd procesu, więc do skorowidza bierzemy
    dopiero to, co stoi po nagłówku sekcji z ryzykami.
    """
    poz, w_ryzykach = [], False
    for wlvl, tytul, kotwica in BUP_SPIS:
        if wlvl <= 2:
            w_ryzykach = tytul.startswith('Ryzyka')
            continue
        if w_ryzykach and wlvl == 3:
            m = re.search(r'\s*\(([^)]+)\)\s*$', tytul)
            obszar = m.group(1) if m else 'cały proces'
            poz.append((tytul[:m.start()].strip() if m else tytul,
                        obszar.replace('weryfikacja domeny ', '').replace('weryfikacja w ', ''),
                        kotwica))
    return poz


SCEN_BUP = scenariusze_bup()
assert len(SCEN_BUP) >= 25, f'za mało scenariuszy BUP w skorowidzu: {len(SCEN_BUP)}'

FRAG_A = bpd_punkty(FRAG_A)
FRAG_BCD = bpd_punkty(FRAG_BCD)
FRAG_WALID = bpd_punkty(FRAG_WALID)

FRAG_WALID = strip_head(FRAG_WALID)     # tytuł przechodzi na <h2 id="walidacja">
FRAG_MASKI = strip_head(FRAG_MASKI)     # tytuł przechodzi na <h2 id="maski">

# Rozdz. 11: maski i timestampy Perun czyta się z ekranu, nie z samej tabeli.
FRAG_MASKI = add_section_shots(FRAG_MASKI, {
    'maski-perun': (['screens/nor/image11.png', 'screens/bup/image52.png'], {
        'screens/nor/image11.png': 'Logi obliczeń Perun4V: komplet zadań zakończonych powodzeniem',
        'screens/bup/image52.png': 'Status obliczeń z podziałem na godziny i etapy raportowania'}),
    'maski-minio': (['screens_kreatoridcf/okno_postep.png'], {
        'screens_kreatoridcf/okno_postep.png': 'Publikacja na MinIO: okno postępu przesyłania i pakowania plików'}),
})

# ══════════════════════════════════════════════════════════════════════════
# 8. CSS
# ══════════════════════════════════════════════════════════════════════════
CSS = """
:root{
  --ink:#12202e; --ink2:#3d5163; --line:#d6dfe8; --line2:#eaf0f5;
  --bg:#ffffff; --bg2:#f6f9fc; --accent:#0b5faa; --accent2:#e8f1fa;
  --ok:#1a7f37; --okbg:#e8f6ec; --warn:#9a6700; --warnbg:#fdf6e3;
  --err:#b3261e; --errbg:#fdeceb; --auto:#3a6ea5; --autobg:#eef4fb;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font:15px/1.62 "Segoe UI",-apple-system,Roboto,Arial,sans-serif;color:var(--ink);background:var(--bg)}
.layout{display:grid;grid-template-columns:274px minmax(0,1fr);align-items:start}
/* ── nawigacja ── */
nav.side{position:sticky;top:0;height:100vh;overflow-y:auto;background:var(--bg2);
  border-right:1px solid var(--line);padding:18px 14px 40px}
nav.side .brand{font-weight:700;font-size:15px;letter-spacing:.2px;color:var(--accent);margin-bottom:2px}
nav.side .ver{font-size:11.5px;color:var(--ink2);margin-bottom:14px}
nav.side a{display:block;padding:5px 8px;color:var(--ink2);text-decoration:none;font-size:13px;border-radius:5px}
nav.side a:hover{background:var(--accent2);color:var(--accent)}
nav.side a.l2{padding-left:20px;font-size:12.3px;color:#61748a}
nav.side hr{border:0;border-top:1px solid var(--line);margin:10px 4px}
main{padding:0 40px 90px;max-width:1180px}
/* ── typografia ── */
h1{font-size:29px;line-height:1.25;margin:34px 0 6px;color:var(--ink)}
h2{font-size:22px;margin:46px 0 14px;padding:9px 0 9px 14px;border-left:5px solid var(--accent);
   background:linear-gradient(90deg,var(--accent2),transparent)}
h3{font-size:17.5px;margin:30px 0 10px;color:#0d3f74}
h4{font-size:15px;margin:20px 0 8px;color:var(--ink)}
h5{font-size:14px;margin:14px 0 6px;color:var(--ink2)}
p{margin:9px 0}
code{background:#eef2f6;padding:1px 5px;border-radius:4px;font:12.6px/1.5 "Cascadia Mono",Consolas,monospace}
a{color:var(--accent)}
.lead{font-size:15.2px;color:var(--ink2);background:var(--bg2);border-left:3px solid var(--line);
  padding:10px 14px;border-radius:0 6px 6px 0}
.lead p{margin:0 0 7px}
ul.sub{margin:5px 0 5px;padding-left:19px;list-style:square}
ul.sub li{margin:2px 0}
ul.kv.meta{background:var(--bg2);border:1px solid var(--line);border-radius:6px;
  padding:9px 14px 9px 32px;margin:8px 0 12px;font-size:13.3px}
.lead ul,ul.kv{margin:6px 0 0;padding-left:19px}
.lead li,ul.kv li{margin:3px 0}
ul.kv>li>b:first-child,.lead li>b:first-child{color:var(--ink)}
.areatag{font-size:12.8px;color:var(--ink2);margin:2px 0 8px}
.note{font-size:13px;color:var(--ink2);background:var(--bg2);border:1px solid var(--line);
  border-radius:6px;padding:9px 12px;margin:10px 0}
.callout{background:var(--warnbg);border:1px solid #eedfae;border-left:4px solid #d4a72c;
  border-radius:0 6px 6px 0;padding:10px 14px;margin:14px 0;font-size:13.6px}
.crit{background:var(--errbg);border:1px solid #f3c9c5;border-left:4px solid var(--err);
  border-radius:0 6px 6px 0;padding:10px 14px;margin:14px 0;font-size:13.6px}
/* ── tabele referencyjne (także te z wycinków markdown, bez klasy) ── */
table.ref,main table:not([class]){border-collapse:collapse;width:100%;max-width:100%;margin:12px 0;
  font-size:13.2px;table-layout:auto}
table.ref th,main table:not([class]) th{background:var(--accent2);text-align:left;padding:7px 9px;
  border:1px solid var(--line);font-weight:600;color:#0d3f74}
table.ref td,main table:not([class]) td{padding:6px 9px;border:1px solid var(--line);vertical-align:top}
table.ref tr:nth-child(even) td,main table:not([class]) tr:nth-child(even) td{background:#fbfdff}
main table:not([class]) code{white-space:normal;word-break:break-word}
table.ref td.na{color:#9aa8b5;text-align:center}
table.ref .code,table.ref .prof{white-space:nowrap;font-family:"Cascadia Mono",Consolas,monospace;font-size:12.3px}
/* ── PULPIT ── */
.pulpit-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;margin:14px 0}
table.pulpit{border-collapse:collapse;width:100%;min-width:940px;font-size:12.7px;background:#fff}
table.pulpit th{background:#eef4fb;color:#0d3f74;font-weight:600;text-align:left;padding:8px 9px;
  border-bottom:1px solid var(--line);position:sticky;top:0;z-index:2}
table.pulpit th.chan,table.pulpit th.t{text-align:center;width:76px;font-size:11.8px}
table.pulpit td{padding:6px 9px;border-bottom:1px solid var(--line2);vertical-align:middle}
table.pulpit td.areacol{font-weight:600;color:#0d3f74;background:#fafcfe;border-right:1px solid var(--line);
  width:210px;font-size:12.4px}
table.pulpit tr.area-hdr td{background:#cfe3f7;color:#0a3d6e;font-weight:700;text-align:center;
  padding:5px;font-size:12.4px;letter-spacing:.3px}
table.pulpit td.code{font-family:"Cascadia Mono",Consolas,monospace;font-size:12px;white-space:nowrap;width:132px}
table.pulpit td.t{text-align:center;color:var(--ink2);width:76px;font-size:12px}
table.pulpit td.chan{text-align:center}
table.pulpit tr.grp td.flow{font-weight:600}
table.pulpit tr.sub td.flow{padding-left:26px;color:var(--ink2)}
table.pulpit tr.sub{background:#fcfdfe}
table.pulpit .arw{color:var(--accent);font-size:11px}
table.pulpit .tree{color:#8fb4d6;font-family:monospace}
.chip{display:inline-block;width:15px;height:15px;border-radius:3px;background:#5cb85c;
  box-shadow:inset 0 0 0 1px rgba(0,0,0,.12)}
/* ── karta dokumentu i zapisy ── */
.fill{display:inline-block;min-width:150px;padding:1px 8px;border-bottom:1px dashed var(--ink2);
  color:var(--ink2);font-style:italic}
table.meta2 th{width:230px;text-align:left;background:var(--bg2);color:var(--ink);font-weight:600}
table.form td{height:26px}
table.form td.lin{border-bottom:1px solid var(--ink2)}
.podpis{display:flex;gap:38px;flex-wrap:wrap;margin:14px 0 4px}
.podpis span{flex:1 1 210px;border-top:1px solid var(--ink2);padding-top:4px;font-size:11.6px;
  color:var(--ink2)}
.qmark{display:inline-block;padding:0 5px;border:1px solid var(--line);border-radius:9px;
  background:var(--bg2);font-size:11px;font-weight:600;color:var(--ink2);text-decoration:none}
ul.fbpola{margin:8px 0 0;padding:8px 10px 8px 26px;background:var(--bg2);border-radius:6px;
  border:1px solid var(--line);font-size:12.4px}
ul.fbpola li{margin:2px 0}
ul.fbpola b{color:var(--ink)}
/* ── czynności ── */
.cblock{margin:16px 0;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.cblock>h4{margin:0;padding:8px 13px;font-size:13.6px;border-bottom:1px solid var(--line)}
.cblock.auto>h4{background:var(--autobg);color:#22456d}
.cblock.dysp>h4{background:var(--okbg);color:#12602a}
.cblock.fall>h4{background:var(--errbg);color:#8f221b}
table.acts{border-collapse:collapse;width:100%;font-size:13.3px}
table.acts td{padding:9px 12px;border-bottom:1px solid var(--line2);vertical-align:top}
table.acts tr:last-child td{border-bottom:0}
td.cid{width:56px;font-family:"Cascadia Mono",Consolas,monospace;font-size:12px;color:var(--accent);font-weight:600}
td.ctit{width:236px}
td.ctit .who{font-size:11.6px;color:var(--ink2);margin-top:3px;font-style:italic}
td.ctit .warun{font-size:12.2px;color:#8f221b;margin-top:4px}
td.ctit .fkod{font-family:"Cascadia Mono",Consolas,monospace;font-size:11.4px;color:var(--ink2);margin-top:4px}
.extras{margin-top:7px;display:flex;flex-wrap:wrap;gap:6px}
.mini{font-size:11.8px;background:var(--bg2);border:1px solid var(--line);border-radius:4px;padding:2px 7px}
.mini.ok{background:var(--okbg);border-color:#c3e6cd}
a.mini.lnk{text-decoration:none;background:#fff}
/* ── stany / kafelki ── */
img.tile{width:19px;height:19px;vertical-align:middle;image-rendering:auto}
.tcell{display:inline-flex;flex-direction:column;align-items:center;margin:0 7px 0 0;min-width:66px}
.tlab{font-size:9.6px;color:var(--ink2);margin-top:2px;text-align:center;line-height:1.15}
details.card{border:1px solid var(--line);border-radius:8px;margin:9px 0;background:#fff}
details.card>summary{cursor:pointer;padding:9px 13px;font-size:13.6px;list-style:none;
  display:flex;align-items:center;gap:10px;flex-wrap:wrap}
details.card>summary::-webkit-details-marker{display:none}
details.card>summary:before{content:"▸";color:var(--accent);font-size:12px}
details.card[open]>summary:before{content:"▾"}
details.card[open]>summary{border-bottom:1px solid var(--line);background:var(--bg2)}
.ccode{font-family:"Cascadia Mono",Consolas,monospace;font-weight:700;color:#0d3f74}
.cname{color:var(--ink2)}
.cnt{margin-left:auto;font-size:11.4px;color:#7e8fa0;background:var(--bg2);padding:1px 8px;border-radius:10px}
.cmeta{padding:9px 14px;font-size:12.7px;color:var(--ink2);background:#fbfdff;border-bottom:1px solid var(--line2)}
.cmeta p{margin:3px 0}
table.states{border-collapse:collapse;width:100%;font-size:12.7px}
table.states th{background:var(--bg2);text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);font-size:12px}
table.states td{padding:7px 10px;border-bottom:1px solid var(--line2);vertical-align:top}
table.states td.tiles{white-space:nowrap;width:230px}
table.states td.katcol{width:132px;white-space:nowrap}
table.states td.proc{width:30%}
/* ── kategorie działania A–D (triage stanów) ── */
.kat{display:inline-block;font-size:10.6px;font-weight:600;letter-spacing:.02em;
  padding:2px 7px;border-radius:9px;border:1px solid;white-space:nowrap}
.kat b{font-weight:800;margin-right:3px}
.katA{background:#eaf7ee;border-color:#9ed3b0;color:#1c6b3a}
.katB{background:#fff6e3;border-color:#e8c98a;color:#8a5a10}
.katC{background:#fdeee3;border-color:#eeb98a;color:#8f4a10}
.katD{background:#fdeaea;border-color:#e8a3a3;color:#8f1f1f}
.kat.mini{font-size:10px;padding:1px 6px}
.katsum{display:inline-flex;gap:4px}
tr[data-kat="C"] td.proc,tr[data-kat="D"] td.proc{background:#fffafa}
tr[data-kat="D"]{background:#fffbfb}
table.legend td.tl{width:52px;text-align:center}
table.legend td.enum{width:190px}
/* ── opisy plików per profil pulpitu ── */
table.opisy td.kod{font-family:"Cascadia Mono",Consolas,monospace;white-space:nowrap;font-weight:600}
table.opisy th:nth-child(3),table.opisy td:nth-child(3){width:64px;text-align:center}
.prof{display:inline-block;font-family:"Cascadia Mono",Consolas,monospace;font-size:10.4px;
  font-weight:700;padding:1px 6px;border-radius:4px;border:1px solid}
.p2cct{background:#e8f1fb;border-color:#a9c8e8;color:#14508f}
.p3col{background:#eef0fb;border-color:#b4bbe8;color:#3a3f8f}
.p2ms{background:#eef7ea;border-color:#b3d6a4;color:#2c6b1f}
.pmin{background:#f4f0fa;border-color:#c8b6e2;color:#5c3a8f}
.psftp{background:#fdf3e6;border-color:#e5c48f;color:#8a5a10}
h4.opis-h{margin:18px 0 7px;font-size:14px;color:var(--ink)}
/* ── ekrany ── */
.grid{display:block;margin:16px 0}
/* ekran w rozmiarze naturalnym, wyśrodkowany; szerszy niż kolumna przewija się we własnej ramce */
figure.shot{margin:16px auto;border:1px solid var(--line);border-radius:7px;background:#fff;
  width:max-content;max-width:100%;overflow-x:auto}
figure.shot img{display:block;margin:0 auto;background:#fafcfe;max-width:none}
/* ekran wpięty w tok listy: mieści się w kolumnie zamiast przewijać. Ramka z przewijaniem
   wewnątrz <li> jest dla paginatora Chrome blokiem nierozdzielnym i rozdmuchuje PDF
   (311 → 452 strony przy ośmiu takich ekranach), a treści tych zrzutów nic nie ubywa. */
figure.shot.fit{width:auto;overflow:visible}
figure.shot.fit img{max-width:100%;height:auto}
figure.shot figcaption{font-size:12.2px;color:var(--ink2);padding:7px 11px;border-top:1px solid var(--line2);
  text-align:center;position:sticky;left:0;
  background:var(--bg2)}
/* ── bramki czasowe fazy ── */
.fazatimes{margin:12px 0 6px;border:1px solid var(--line);border-radius:8px;padding:2px 14px 10px;
  background:#fbfdff}
.fazatimes h4{margin:12px 0 6px;font-size:13.2px;color:#0d3f74}
.fazatimes table.ref{margin:6px 0 0}
.fazatimes .note{margin:8px 0 0}
/* ── powielony ekran przy odwołaniu do czynności ręcznej ── */
.refbox{margin:10px 0 4px;border-left:3px solid var(--accent2);padding-left:10px}
.reflab{font-size:11.6px;color:var(--ink2);margin-bottom:5px}
.grid.tight{margin:0}
figure.shot.ref figcaption{font-size:11.4px;padding:5px 9px}
.iconshead{font-size:12.3px;color:var(--ink2);margin:12px 0 5px}
.iconstrip{display:flex;flex-wrap:wrap;gap:9px;align-items:flex-start;margin:6px 0 12px}
.icell{display:flex;flex-direction:column;align-items:center;width:132px;border:1px solid var(--line);
  border-radius:6px;padding:6px;background:#fff}
.icell img{max-width:100%;display:block}
.icell small{font-size:10.2px;color:var(--ink2);text-align:center;margin-top:4px;line-height:1.25}
/* ── czynności ręczne ── */
.cact{border:1px solid var(--line);border-radius:9px;padding:4px 18px 16px;margin:18px 0;background:#fff}
.cact h3{margin-top:14px}
ol.steps{padding-left:22px}
ol.steps li{margin:6px 0}
/* ── separator części dokumentu ── */
.part{margin:52px 0 26px;padding:16px 20px;border-radius:10px;background:var(--accent);
  color:#fff;font-size:21px;font-weight:600;letter-spacing:.01em}
.part span{display:block;font-size:11.6px;letter-spacing:.22em;text-transform:uppercase;
  opacity:.78;margin-bottom:3px;font-weight:600}
nav.side a.pt{margin-top:14px;font-size:10.8px;letter-spacing:.14em;text-transform:uppercase;
  color:var(--accent);font-weight:700;border-bottom:1px solid var(--line2);padding-bottom:5px}
/* ── skorowidz awaryjny ── */
table.skorowidz td:first-child{width:38%}
table.skorowidz td.flow{width:22%}
table.skorowidz .who{font-size:11.4px;color:var(--ink2);margin-top:2px}
/* ── stan pulpitu per zdarzenie ── */
.evp{border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:8px;
  padding:12px 15px 14px;margin:16px 0;background:var(--bg2)}
.evp h5{margin:0 0 6px;font-size:14px;color:var(--accent)}
.evp p{margin:0 0 10px;font-size:13.2px}
.evp .pulpit-wrap{border:0;overflow-x:auto}
table.evtab{min-width:720px;background:#fff}
table.evtab th{position:static}
table.evtab td.chan{text-align:center}
table.evtab td.sit{font-size:12.2px;color:var(--ink2);min-width:230px}
/* ── checklisty ── */
.chk{border:1px solid var(--line);border-radius:8px;padding:12px 16px;background:var(--bg2);margin:12px 0}
.chk h4{margin-top:0}
.chk label{display:block;padding:3px 0;font-size:13.4px}
.chk input{margin-right:8px}
.chk label a{font-size:12px;color:var(--ink2);text-decoration:none;white-space:nowrap}
.chk label a:hover{color:var(--accent);text-decoration:underline}
/* ── stickery: karty do druku ── */
.stickgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:18px;margin:18px 0}
.stick{background:#fffdf3;border:1px solid var(--line);border-left:6px solid #e8b64c;
  border-radius:8px;padding:12px 16px 14px;break-inside:avoid}
.stick h4{margin:0 0 8px;font-size:14.4px}
.stick ol{margin:0;padding-left:20px}
.stick li{margin:5px 0;font-size:13.2px;line-height:1.45}
.stick li a{color:var(--ink);text-decoration:none;border-bottom:1px dotted var(--accent)}
.stick li a:hover{color:var(--accent)}
/* ── ryzyka ── */
h4.risk-h{background:var(--errbg);border-left:4px solid var(--err);padding:7px 12px;border-radius:0 6px 6px 0;
  margin-top:22px;font-size:14.6px}
details.gal>summary{cursor:pointer;padding:8px 12px;background:var(--bg2);border:1px solid var(--line);
  border-radius:7px;font-size:13.3px}
/* ── procedury źródłowe przepisane z Worda ── */
p.podkrok{font-weight:600;margin:14px 0 4px;padding-left:11px;border-left:3px solid var(--line)}
:target{scroll-margin-top:12px}
h4[id^="nor03-"],h5[id^="nor03-"],h6[id^="nor03-"],
h4[id^="bup03-"],h5[id^="bup03-"],h6[id^="bup03-"]{scroll-margin-top:12px}
h6[id^="bup03-"]:target,p.podkrok:target{background:var(--warnbg);border-radius:4px;
  box-shadow:0 0 0 6px var(--warnbg)}
/* ── stopka / druk ── */
footer{margin-top:60px;padding-top:16px;border-top:1px solid var(--line);font-size:12.3px;color:var(--ink2)}
/* dokument drukowany jest w formacie A4 (domyślny Letter obcinał szersze tabele) */
@page{size:A4;margin:13mm 11mm}
@media print{
  nav.side{display:none}
  /* zabezpieczenie na wypadek ekranu bez klasy „shot" (treść z plików zewnętrznych).
     Reguła obejmuje wyłącznie obrazy w figurach: „main img" nadpisałoby wysokość kafelków
     (img.tile 19×19) i rozdęło tabele stanów o ponad 100 stron. */
  main figure img{max-width:100%}
  .layout{display:block}
  main{padding:0;max-width:none}
  /* w druku wszystko rozwinięte, ale z zachowaniem tytułów kart (kod + nazwa pliku) */
  details{display:block}
  details>summary{list-style:none;font-weight:600;background:var(--bg2);border-bottom:1px solid var(--line)}
  details>summary:before{content:""}
  details::details-content{content-visibility:visible;display:block;block-size:auto}
  /* pulpit musi zmieścić się w szerokości strony */
  .pulpit-wrap{overflow:visible;border:0}
  table.pulpit{min-width:0;font-size:8.6px;width:100%}
  table.pulpit th,table.pulpit td{padding:3px 4px}
  table.pulpit td.areacol{width:auto}
  table.pulpit th.chan,table.pulpit th.t,table.pulpit td.t,table.pulpit td.chan{width:auto;font-size:8px}
  table.ref,main table:not([class]),table.states{font-size:9.4px}
  .grid{grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}
  /* nagłówek na dole strony bez treści pod spodem zmusza do przewracania kartki w tę i z powrotem */
  h2,h3,h4,h5,h6{break-after:avoid}
  /* pojedyncza linia akapitu oderwana od reszty czyta się jak urwane zdanie */
  p,li,td,th{orphans:2;widows:2}
  /* nagłówek tabeli powtarzany na każdej stronie: katalog stanów i pulpit ciągną się długo */
  thead{display:table-header-group}
  figcaption{break-before:avoid}
  /* część zaczyna nową stronę; bez wypełnienia, żeby nie zalewać wydruku tuszem */
  .part{break-before:page;background:#fff;color:var(--ink);border-top:3px solid var(--ink);
    border-radius:0;padding:10px 0 6px;font-size:18px}
  .part span{opacity:1;color:var(--ink2)}
  figure.shot,.cblock,.refbox{break-inside:avoid}
  /* w druku ekran skalujemy do szerokości strony, na ekranie zostaje rozmiar naturalny */
  figure.shot{width:auto;overflow:visible}
  /* ekran nie zajmuje całej strony: 33 najwyższe zrzuty schodzą do 185 mm, reszta bez zmian */
  figure.shot img{max-width:100%;max-height:185mm;height:auto;width:auto}
  tr{break-inside:auto}       /* wiersze czynności z powielonym ekranem bywają dłuższe niż strona */
  #cmt-toolbar,#cmt-panel,.cmt-pin{display:none!important}
}
@media(max-width:1000px){
  .layout{grid-template-columns:1fr}
  nav.side{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}
  main{padding:0 18px 60px}
}
"""

# ── ekrany pulpitu per przypadek ──────────────────────────────────────────
PULPIT_A_SHOTS = ['screens/ccm/ccm-004.png', 'screens/ccm/ccm-056.png',
                  'screens/ccm/ccm-051.png', 'screens/ccm/ccm-026.png']
CAPS_A = {
    'screens/ccm/ccm-004.png': 'Pulpit IDCC z pełną listą plików FIDx, czasami granicznymi i kolumnami statusów',
    'screens/ccm/ccm-056.png': 'IDCC(a): wiersz AC FID1-831 ze statusem W (wysłany ręcznie) i fioletowym (po CET)',
    'screens/ccm/ccm-051.png': 'IDCC(a): wiersz MD250 FID1-250 ze statusem R (ręczny)',
    'screens/ccm/ccm-026.png': 'IDCC(a): dymek kafelka FID1-250 z nazwą i wersją pliku (wersja 5)',
}
PULPIT_BE_SHOTS = ['screens/ccm/ccm-015.png', 'screens/ccm/ccm-098.png', 'screens/ccm/ccm-059.png']
CAPS_BE = {
    'screens/ccm/ccm-015.png': 'Pulpit „IDCC (do 3C) z ATC i SFTP" obsługujący iteracje (b), (c) i (d)',
    'screens/ccm/ccm-098.png': 'Nagłówek pulpitu iteracji śróddziennych z wyborem doby handlowej',
    'screens/ccm/ccm-059.png': 'IDCC(d): obszar Individual Validation z potwierdzeniem zmiany statusu',
}


# ══════════════════════════════════════════════════════════════════════════
# 9. SKŁADANIE DOKUMENTU
# ══════════════════════════════════════════════════════════════════════════
NAV = [
    ('ch', 'Karta dokumentu', '#karta', [
        ('Metryka', '#karta-metryka'), ('Historia zmian', '#karta-historia'),
        ('Zasady stosowania', '#karta-zasady'), ('System oznaczeń', '#karta-oznaczenia'),
        ('Dokumenty źródłowe', '#karta-zrodla')]),

    ('part', 'Wprowadzenie do procesu', '#cz1'),
    ('ch', 'Proces IDCC: cel, zakres i podział na grupy', '#s1', [
        ('Role i eskalacja', '#role')]),
    ('ch', 'Kontekst procesu (BPD)', '#bpd', [
        ('Skróty i zakres PSE', '#proc-pse'), ('IDCC(a): kroki BPD', '#proc-a'),
        ('IDCC(b)–(d): kroki BPD', '#proc-bcd')]),

    ('part', 'Definicje', '#cz2'),
    ('ch', 'Pulpit dyspozytorski: układ i język', '#s2', [
        ('Układ pulpitu IDCC(a)', '#s2-uklad'), ('Układ pulpitu IDCC(b)–(e)', '#s2-uklad-be'),
        ('Podstawienie iteracji', '#s2-podst'), ('Profile kolumn', '#s2-profile')]),
    ('ch', 'Legenda kafelków', '#s2-legenda', []),
    ('ch', 'Bramki czasowe TET/CET i harmonogram', '#s2-czasy', [
        ('Harmonogram HLBP', '#harmonogram'), ('Tabela zbiorcza v4.1', '#hlbp-zbiorcza')]),
    ('ch', 'Identyfikatory: maski, numery, ścieżki', '#maski', [
        ('Maski pliku IVA', '#maski-iva'), ('Numery Message Viewer', '#maski-mv'),
        ('Timestampy Perun4V', '#maski-perun'), ('Ścieżki MinIO', '#maski-minio'),
        ('Opisy plików per typ i profil', '#opisy-plikow')]),

    ('part', 'Przebieg normalny', '#cz3'),
    ('ch', 'Przebieg nominalny iteracji', '#s6', [
        ('Sześć kroków iteracji', '#hd-6krokow'), ('IDCC(a): monitoring FID1-928', '#hd-a')]),
    ('ch', 'Obsługa CCM: czynności ręczne', '#s3',
     [(a['tytul'].split('—')[0].strip(), '#' + a['id']) for a in CCM_ACTIONS] +
     [('Instrukcja użytkownika CCM: pełna treść', '#ccm-instrukcja')]),
    ('ch', 'Grupa I: IDCC(a)', '#s4', [('Pulpit IDCC(a)', '#s4-pulpit')] +
     [(f['nazwa'].split('—')[0].strip(), '#' + f['id']) for f in FAZY_A]),
    ('ch', 'Grupa II: IDCC(b)–(e)', '#s5', [('Pulpit iteracji śróddziennej', '#s5-pulpit')] +
     [(f['nazwa'].split('—')[0].strip(), '#' + f['id']) for f in FAZY_BCD]),
    ('ch', 'Walidacja domeny FBA (DA/LTA)', '#walidacja', [
        ('Tryb normalny (NOR)', '#wal-nor'), ('Tryb backup (BUP)', '#wal-bup'),
        ('Typowe błędy i reakcje', '#wal-bledy'),
        ('Procedura źródłowa NOR_03', '#nor03'), ('Procedura źródłowa BUP_03', '#bup03')]),

    ('part', 'Ryzyka', '#cz4'),
    ('ch', 'Ryzyka procesu IDCC', '#ryzyka', [
        ('Skorowidz U01–U23', '#ukody'), ('Karty ryzyk R01–R29', '#rkarty'),
        ('Ryzyka według aplikacji', '#ryzyka-app')]),
    ('ch', 'Kody ACK i komunikaty błędów', '#ack', []),

    ('part', 'Procedury awaryjne', '#cz5'),
    ('ch', 'Skorowidz awaryjny: objaw → procedura', '#skorowidz', [
        ('Objawy na pulpicie', '#skorowidz-fazy'), ('Awarie walidacji FBA', '#skorowidz-fba')]),
    ('ch', 'Tryby zastępcze i scenariusze awaryjne', '#awarie', [
        ('IVA BACKUP: zasady', '#hd-iva-backup'), ('ERR-I', '#hd-erri'),
        ('Process failed', '#hd-pf'), ('B1: brak transferu sFTP', '#B1'),
        ('B2: za mały plik', '#B2'), ('B3: czarny agregat', '#B3'),
        ('B4: ręczny upload IVA', '#B4')]),
    ('ch', 'Zasady szczególne i działania backupowe', '#zasady', [
        ('Ręczna generacja w KreatorIDCF', '#kreator')]),
    ('ch', 'Katalog stanów kafelków', '#stany', [
        ('Kategorie działania A–D', '#kat-legenda'),
        ('Katalog stanów AC dla IDCC(a)', '#stany-831'),
        ('Katalog stanów Final Intraday NTC dla IDCC(a)', '#stany-921')]),
    ('ch', 'Procedury P01–P06 i narzędziowe', '#procedury', []),

    ('part', 'Materiały dyżurowe', '#cz6'),
    ('ch', 'Narzędzia, kanały i kontakty', '#narzedzia', [('Kontakty operacyjne', '#kontakty')]),
    ('ch', 'Dane referencyjne', '#refer', [
        ('Buckety MinIO', '#buckety'), ('Mapa relacji', '#mapa'), ('Kwestie otwarte', '#todo')]),
    ('ch', 'Szablony maili Core ID', '#maile', []),
    ('ch', 'Zapisy z dyżuru', '#zapisy', [
        ('Karta A.4: formularz', '#karta-a4'), ('Kiedy wpis obowiązkowy', '#karta-a4-kiedy')]),
    ('ch', 'Checklisty dyżuru i stickery', '#check', [
        ('Obsługa na punkcie: karta skrócona', '#punkt'),
        ('Checklisty kontrolne', '#check-listy'), ('Stickery', '#stickery')]),
]

RZYM = ['I', 'II', 'III', 'IV', 'V', 'VI']


def render_nav():
    """Spis treści: separatory części + rozdziały z numerami policzonymi przy budowie."""
    out = ['<div class="brand">PROCEDURA IDCC — TSO / PSE</div>',
           f'<div class="ver">{DOCVER} · {DOCDATE}</div>',
           '<a href="#top">▲ Początek dokumentu</a><hr>']
    czesc = 0
    for wpis in NAV:
        if wpis[0] == 'part':
            czesc += 1
            out.append(f'<a class="pt" href="{wpis[2]}">CZĘŚĆ {RZYM[czesc - 1]} · {esc(wpis[1])}</a>')
            continue
        _, lab, href, subs = wpis
        n = NUMS.get(href.lstrip('#'))
        out.append(f'<a href="{href}"><strong>{esc((n + ". " if n else "") + lab)}</strong></a>')
        for sl, sh in subs:
            sn = NUMS.get(sh.lstrip('#'))
            out.append(f'<a class="l2" href="{sh}">{esc((sn + " " if sn else "") + sl)}</a>')
    return '\n'.join(out)


CHECKLISTY = [
    ('Przed startem iteracji', [
        ('Pulpit CCM otwarty na właściwej dobie handlowej', '#c2'),
        ('Tryb odświeżania: szybki (30 s); w oknie walidacji ultraszybki (10 s)', '#c3'),
        ('Powiadomienia przeglądarki: Dozwolone (wykonany Test powiadomień)', '#c4'),
        ('Dostęp potwierdzony: Perun4V, MinIO, Core CC Tool, ZP, kdm6@pse.pl', '#F0'),
        ('Ustalony podział czynności z drugim stanowiskiem', '#F0'),
    ]),
    ('Kontrola przebiegu iteracji IDCC(b)/(c)/(d)', [
        ('GLSK (FIDx-607) i CBCORA (FIDx-617) — po 2 zielone kafelki', '#F1'),
        ('Paczka ZIP IDx do Perun — MinIO i sFTP/ZP wysł. zielone', '#F2'),
        ('Rozwinięty agregat — komplet 9 składowych zielonych', '#c7'),
        ('Perun4V — właściwy BD, użytkownik sFTP@pse.pl, 0 Failed TS', '#maski-perun'),
        ('IVA (FIDx-710) — 3 zielone kafelki', '#F3'),
        ('Raporty IDx z Perun — sFTP/ZP wysł. zielony', '#st-RAP-PERUN-IDx'),
        ('Paczka ATC (PERUN_IDx_ATC) — MinIO i sFTP/ZP wysł. zielone', '#F4'),
        ('IVA_ATC (FIDx-710_ATC) i Raporty ATC — zielone', '#st-FIDx-710-ATC'),
        ('ATC Based Validation (FIDx-928) — zielony w terminie TET', '#st-FIDx-928'),
        ('AC (FIDx-831) — 2 zielone kafelki, wersja zgodna z ZP', '#F5'),
        ('Final Intraday NTC (FIDx-921) — sFTP/ZP wysł. zielony', '#F6'),
        ('Raport CCA odczytany na kdm6 — niepoliczone TS i wartości IVA ocenione', '#hd-6krokow'),
    ]),
    ('Kontrola przebiegu iteracji IDCC(a)', [
        ('ATC Based Validation (FID1-928) — wersja 2 zielona po 13:15 D-1', '#A3'),
        ('AC (FID1-831) — 2 zielone kafelki przed TET 13:50', '#A2'),
        ('Final Intraday NTC (FID1-921) — sFTP/ZP wysł. zielony (TET 14:45)', '#A4'),
        ('MD250 (FID1-250) — tylko przy decouplingu SDAC (TET 17:24)', '#A5'),
        ('Zdolności na granicach PSE zweryfikowane i potwierdzone do CCC', '#hd-a'),
    ]),
    ('Po każdym działaniu ręcznym', [
        ('Wpis w karcie A.4: data, iteracja, kod FIDx, stan przed/po, procedura, ryzyko, wersja', '#P06'),
        ('Zgłoszenie ryzyka do CIZ, WPO, PSE-I', '#kontakty'),
        ('Weryfikacja skutku w narzędziu docelowym (CCCt Message Viewer — status Processed)', '#maski-mv'),
        ('Pozycje ze statusem ręcznym „R" przekazane następnej zmianie', '#c11'),
    ]),
]

# ── STICKERY: krótkie kroki działania (jedno źródło → sekcja 14.2 + STICKERY_IDCC.md) ──
STICKER_STEPS = [
    ('🟢 Start dyżuru', [
        ('Zaloguj się do CCM i otwórz właściwy pulpit', '#c1'),
        ('Ustaw dobę handlową', '#c2'),
        ('Sprawdź bramki czasowe bieżącej iteracji', '#s2-czasy'),
        ('Przejdź checklistę przed startem', '#check'),
    ]),
    ('👁 Monitorowanie IDCC(b)–(e)', [
        ('Wykonaj 6 kroków przebiegu nominalnego', '#hd-6krokow'),
        ('Podstaw prefiks iteracji pod kod FIDx', '#s2-podst'),
        ('Perun4V: sprawdź timestampy (0 Failed)', '#maski-perun'),
        ('Rozpoznaj status kafelka wg legendy', '#s2-legenda'),
        ('Sprawdź stany kodu w katalogu', '#stany'),
    ]),
    ('👁 Monitorowanie IDCC(a)', [
        ('Monitoruj FID1-928: wersja 2 zielona po 13:15 D-1', '#hd-a'),
        ('Brak wersji 2 po 14:30: MinIO cca/…, potem telefon do CCC', '#hd-a'),
        ('Pilnuj AC (FID1-831) pobranego z ZP', '#A2'),
        ('Pilnuj finalnych NTC (FID1-921)', '#A4'),
        ('Kroki PSE w iteracji (a) wg BPD', '#proc-a'),
    ]),
    ('📤 Wysyłka ręczna i status R', [
        ('Wyślij plik przed CET: PPM, Wyślij', '#c9'),
        ('Wyślij po CET: PPM, Wyślij po CET', '#c10'),
        ('Ustaw lub przywróć status ręczny R', '#c11'),
        ('Sprawdź maskę pliku przed wysyłką', '#maski-iva'),
        ('Odnotuj działanie w karcie A.4', '#P06'),
    ]),
    ('⚠️ Kafelki alarmowe', [
        ('Czerwony „?" (brak ACK): sprawdź Message Viewer CCCt', '#R06'),
        ('Czerwony „!" (za mały plik): procedura B2', '#B2'),
        ('Czarny agregat (brak paczki ZIP): procedura B3', '#B3'),
        ('ACK Rejected: odczytaj kod odrzucenia', '#ack'),
        ('Pozostałe scenariusze awaryjne', '#hd-inne'),
    ]),
    ('🧯 Walidacja: problemy', [
        ('ERR-I (część TS niepoliczona): czekaj na IVA BACKUP', '#hd-erri'),
        ('Process failed (0 TS): wyślij IVA BACKUP', '#hd-pf'),
        ('Zasady wysyłki IVA BACKUP', '#hd-iva-backup'),
        ('Brak transferu sFTP ponad 30 min: procedura B1', '#B1'),
        ('Awaria ECP/EDX: ręczny upload IVA (B4)', '#B4'),
        ('Tryb backup BUP: paczka ręczna, F308', '#wal-bup'),
    ]),
    ('🛠 Awarie narzędzi', [
        ('Brak dostępu do CCM', '#R01'),
        ('Brak dostępu do Core CC Tool', '#R03'),
        ('Ręczny upload do CCCt (Manual Upload)', '#P01'),
        ('Pobranie pliku z ZP i wysyłka', '#P02'),
        ('Ręczne uruchomienie obliczeń w Perun4V', '#P03'),
        ('Logowanie i nawigacja w narzędziach', '#procedury'),
    ]),
    ('📦 Dane wejściowe PSE', [
        ('Faza TSO Data Gathering: komplet plików', '#F1'),
        ('GLSK (FIDx-607): stany i działania', '#st-FIDx-607'),
        ('CBCORA (FIDx-617): stany i działania', '#st-FIDx-617'),
        ('Publikacja z Kreatora IDCF (GLSK/CBCORA/RA)', '#N08'),
        ('Składowe paczki do Perun4V', '#F2'),
    ]),
    ('📣 Komunikacja i eskalacja', [
        ('Wybierz właściwy szablon maila Core ID', '#proc-mail'),
        ('Telefony: CCC, USY, kdm6', '#kontakty'),
        ('Znajdź kartę ryzyka i skrót działania', '#rkarty'),
        ('Skorowidz ryzyk uniwersalnych U01–U23', '#ukody'),
        ('Fallbacki iteracji (b)–(d) wg BPD', '#proc-bcd'),
    ]),
]


def render_skorowidz():
    """Skorowidz awaryjny: objaw na pulpicie → fallback przy fazie.

    Fallbacki zostają przy swoich fazach (kontekst iteracji), a ta tabela jest wejściem
    po objawie: dyspozytor czyta warunek i skacze do właściwego wiersza.
    """
    rows = []
    for grupa, fazy, gid in (('Grupa I: IDCC(a)', FAZY_A, 's4'), ('Grupa II: IDCC(b)–(e)', FAZY_BCD, 's5')):
        for f in fazy:
            for fb in f.get('fallbacki', []):
                kod = f' <span class="code">{esc(fb["kod"])}</span>' if fb.get('kod') else ''
                rows.append(
                    f'<tr><td>{esc(fb["warunek"])}</td>'
                    f'<td class="flow"><a href="#{f["id"]}">{esc(f["nazwa"].split("—")[0].strip())}</a>'
                    f'<div class="who">{esc(grupa)}</div></td>'
                    f'<td><a href="#fb-{esc(fb["id"])}">{esc(fb["tytul"])}</a>{kod}</td></tr>')
    return ('<table class="ref skorowidz"><thead><tr><th>Objaw / warunek</th><th>Faza</th>'
            '<th>Procedura fallbackowa</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def render_skorowidz_fba():
    """Skorowidz awaryjny walidacji domeny FBA: objaw → rozwiązanie w BUP_03.

    Scenariusze są przepisane w rozdz. o walidacji, ale w zwiniętym bloku z całą procedurą
    źródłową. Bez tej tabeli dyspozytor nie trafia do nich po objawie.
    """
    rows = ''.join(
        f'<tr><td><a href="#{k}">{esc(objaw)}</a></td>'
        f'<td class="flow">{esc(obszar)}</td>'
        f'<td><a href="#{k}">Szczegółowe rozwiązanie</a> '
        f'<span class="code">BUP_03</span></td></tr>'
        for objaw, obszar, k in SCEN_BUP)
    return ('<table class="ref skorowidz"><thead><tr><th>Objaw / warunek</th><th>Obszar</th>'
            '<th>Procedura</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


def render_checklisty():
    out = []
    for title, items in CHECKLISTY:
        lis = ''.join(f'<label><input type="checkbox"> {esc(t)} '
                      f'<a href="{h}" title="przejdź do procedury">▸</a></label>' for t, h in items)
        out.append(f'<div class="chk"><h4>✓ {esc(title)}</h4>{lis}</div>')
    return '\n'.join(out)


A4_KOLUMNY = ['Data i godzina', 'Doba handlowa', 'Iteracja', 'Plik (FID)', 'Stan przed',
              'Stan po', 'Procedura', 'Ryzyko', 'Wersja pliku', 'Zgłoszenie', 'Uwagi']

A4_KIEDY = [
    ('Ręczna wysyłka pliku', '<a href="#c9">C.9</a>, <a href="#c17">C.17</a>'),
    ('Wysyłka po CET', '<a href="#c10">C.10</a>'),
    ('Nadanie i cofnięcie statusu ręcznego', '<a href="#c11">C.11</a>'),
    ('Wysyłka IVA BACKUP', '<a href="#c12">C.12</a>'),
    ('Ręczna generacja danych w KreatorIDCF', '<a href="#kreator">rozdz. Kreator</a>'),
    ('Uruchomienie procedury backupowej', '<a href="#procedury">P01–P05</a>'),
    ('Tryb zastępczy B1–B4', '<a href="#awarie">Tryby zastępcze</a>'),
    ('Odstępstwo od procedury', '<a href="#karta-zasady">Zasady stosowania</a>'),
]


# ── rejestr kwestii otwartych ─────────────────────────────────────────────
# Zastępuje wycinek „TODO" z Inwentarza: dokument proceduralny prowadzi jeden rejestr
# z właścicielem i statusem, a tekst operacyjny odsyła do niego zamiast stawiać znak zapytania.
REJESTR_ROZWIAZANE = [
    ('KW-01', 'Czym jest ryzyko R08 z procedury v5.2 §9?',
     'Brak dostępu do Perun4V. Postępowanie jak w domenie DA: narzędzie stand-alone.'),
    ('KW-02', 'Czy ryzyko R10 istnieje?', 'Nie istnieje; numer nie jest używany.'),
    ('KW-03', 'Dokładna ścieżka nadania statusu ręcznego „R" w CCM.',
     'Rozstrzygnięte treścią instrukcji CCM 2.6, przepisaną w tej procedurze: '
     '<a href="#c11">czynność C.11</a>.'),
]

REJESTR_OTWARTE = [
    ('KW-04', 'Opisy ryzyk R17, R18 i R19, przywołanych w kontaktach CCA, brak definicji w §9.',
     'Zespół CCA', '<a href="#rkarty">Karty ryzyk</a>'),
    ('KW-05', 'Czy istnieje dedykowany adres zespołu CCA, czy zgłoszenia idą zawsze przez '
     'PSE Innowacje?', 'Zespół CCA', '<a href="#kontakty">Kontakty</a>'),
    ('KW-06', 'Bucket MinIO <code>mam/</code>: co zawiera i kiedy jest używany?',
     'PSE Innowacje', '<a href="#buckety">Buckety MinIO</a>'),
    ('KW-07', 'Katalog sieciowy zapisu plików dla IDCC: czy ten sam, co dla domeny DA?',
     'Dyspozytor IDCC', '<a href="#awarie">Tryby zastępcze</a>'),
    ('KW-08', 'Wzorzec wysyłek automatycznych z ZP (wersja +1): czy 14:20 dotyczy doby D+1, '
     'czy jest backupem dla D?', 'Dyspozytor / ZP', '<a href="#F5">Faza 5</a>'),
    ('KW-09', 'Czy ręczne skopiowanie pliku IVA z bucketu <code>perun/</code> do <code>cca/</code> '
     'jest dopuszczalne jako rozwiązanie tymczasowe?', 'PSE Innowacje',
     '<a href="#rkarty">Karty ryzyk</a>'),
    ('KW-10', 'Kanał kontaktu do zespołu utrzymania Kreatora (PLANS).', 'PSE Innowacje',
     '<a href="#kontakty">Kontakty</a>'),
    ('KW-11', 'Nazwa lokalnego narzędzia, którym PSE dostarcza policzone AAC do XBID, gdy proces '
     'centralny zostaje oddany TSO.', 'Dyspozytor IDCC / CCC', '<a href="#A4">Faza A4</a>'),
]

# fraza w treści (po zbudowaniu HTML) → tekst zastępczy i pozycja rejestru kwestii
KWESTIE_W_TEKSCIE = [
    (r'\(❓\s*do weryfikacji dla IDCC[^)]*\)', 'KW-07', 'ścieżka do potwierdzenia'),
    (r'\(❓\s*do weryfikacji ścieżki IDCC[^)]*\)', 'KW-07', 'ścieżka do potwierdzenia'),
    (r'\(❓\s*analogiczna ścieżka[^)]*\)', 'KW-07', 'ścieżka do potwierdzenia'),
    (r'\(❓\s*czy dozwolone[^)]*\)', 'KW-09', 'dopuszczalność do potwierdzenia'),
    (r'\(❓\s*do weryfikacji\)', 'KW-09', 'dopuszczalność do potwierdzenia'),
    (r'\(❓\)', 'KW-09', ''),
    (r'\(❓\s*kanał kontaktu[^)]*\)', 'KW-10', 'kanał kontaktu do potwierdzenia'),
    (r'\(❓\s*(?:jakie narzędzie|nazwa)[^)]*\)', 'KW-11', 'nazwa narzędzia do potwierdzenia'),
    (r'\(❓\s*dokładna ścieżka[^)]*\)', 'KW-03', ''),
    (r'❓\s*[—:,-]?\s*nieznana zawartość[^<]*<a href="#todo">TODO-\d</a>\)', 'KW-06',
     'zawartość nieustalona'),
]


def render_rejestr():
    roz = ''.join(f'<tr id="{i.lower()}"><td class="c"><strong>{esc(i)}</strong></td><td>{p}</td>'
                  f'<td>{o}</td></tr>' for i, p, o in REJESTR_ROZWIAZANE)
    otw = ''.join(f'<tr id="{i.lower()}"><td class="c"><strong>{esc(i)}</strong></td><td>{p}</td>'
                  f'<td>{esc(k)}</td><td>{g}</td></tr>' for i, p, k, g in REJESTR_OTWARTE)
    return f"""<div class="lead"><p>Rejestr pytań, na które właściciele systemów nie udzielili
jeszcze odpowiedzi.</p>
<ul class="kv">
<li><b>Zasada:</b> do czasu rozstrzygnięcia obowiązuje opis podany w treści procedury.</li>
<li><b>Oznaczenie w tekście:</b> miejsce zależne od kwestii otwartej odsyła do pozycji rejestru
znacznikiem <span class="qmark">KW-xx</span>.</li>
<li><b>Aktualizacja:</b> rozstrzygnięcie zgłoś właścicielowi dokumentu
(<a href="#karta-metryka">metryka</a>); pozycja przechodzi wtedy do tabeli rozstrzygniętych.</li>
</ul></div>
<h4>Rozstrzygnięte</h4>
<table class="ref"><thead><tr><th>#</th><th>Pytanie</th><th>Odpowiedź</th></tr></thead>
<tbody>{roz}</tbody></table>
<h4>Otwarte</h4>
<table class="ref"><thead><tr><th>#</th><th>Pytanie</th><th>Skierowane do</th>
<th>Czego dotyczy</th></tr></thead><tbody>{otw}</tbody></table>"""


def kwestie(h):
    """Znaki zapytania z tekstu operacyjnego zamienia na odsyłacz do rejestru kwestii."""
    n = 0
    for wzor, kw, tekst in KWESTIE_W_TEKSCIE:
        badge = f'<a class="qmark" href="#{kw.lower()}">{kw}</a>'
        h, k = re.subn(wzor, (f'({tekst}, ' if tekst else '(') + badge + ')', h)
        n += k
    return h, n


def render_zapisy():
    """Karta A.4 jako formularz zapisu z dyżuru."""
    th = ''.join(f'<th>{esc(k)}</th>' for k in A4_KOLUMNY)
    pusty = '<tr>' + ''.join('<td class="lin">&nbsp;</td>' for _ in A4_KOLUMNY) + '</tr>'
    kiedy = ''.join(f'<tr><td>{esc(co)}</td><td>{gdzie}</td></tr>' for co, gdzie in A4_KIEDY)
    return f"""<div class="lead"><p>Każde działanie ręczne w procesie IDCC zostawia ślad w karcie
A.4. Karta jest zapisem dyżuru: odtwarza przebieg zdarzenia i stanowi podstawę zgłoszenia
ryzyka.</p>
<ul class="kv">
<li><b>Kto prowadzi:</b> dyspozytor wykonujący czynność, bezpośrednio po jej zakończeniu.</li>
<li><b>Procedura:</b> <a href="#procedury">P06</a>.</li>
<li><b>Miejsce przechowywania i okres archiwizacji:</b> {DOPISZ}.</li>
<li><b>Kontrola zapisów:</b> {DOPISZ}.</li>
</ul></div>

<h3 id="karta-a4">§ Karta A.4: formularz zapisu</h3>
<p>Jeden wiersz odpowiada jednemu działaniu ręcznemu. Kolumny „Stan przed" i „Stan po" opisują
kafelki pozycji na pulpicie przed czynnością i po niej.</p>
<table class="ref form"><thead><tr>{th}</tr></thead>
<tbody>{pusty * 4}</tbody></table>
<div class="podpis"><span>Doba handlowa</span><span>Dyspozytor, stanowisko 5</span>
<span>Dyspozytor, stanowisko 6</span><span>Podpis</span></div>

<h3 id="karta-a4-kiedy">§ Kiedy wpis jest obowiązkowy</h3>
<table class="ref"><thead><tr><th>Zdarzenie</th><th>Opis czynności w procedurze</th></tr></thead>
<tbody>{kiedy}</tbody></table>
<p class="note">Wpis w karcie A.4 nie zastępuje zgłoszenia ryzyka do CIZ, WPO i PSE Innowacje
(<a href="#role">poziom 3 eskalacji</a>) ani telefonu do CCC, gdy procedura tego wymaga.</p>"""


def render_stickery():
    cards = ''
    for title, steps in STICKER_STEPS:
        lis = ''.join(f'<li><a href="{h}">{esc(t)}</a></li>' for t, h in steps)
        cards += f'<div class="stick"><h4>{esc(title)}</h4><ol>{lis}</ol></div>'
    return f'<div class="stickgrid">{cards}</div>'


BODY = f"""
<a id="top"></a>
<h1>{DOCTYTUL}</h1>
<p class="lead">Instrukcja obsługi procesu Intraday Capacity Calculation (IDCC) w regionie Core.
Układ dokumentu odpowiada kolejności pracy na dyżurze: proces i pojęcia, przebieg normalny,
ryzyka, procedury awaryjne. Wersja {DOCVER}, {DOCDATE}.</p>

{render_karta()}

<div class="part" id="cz1"><span>Część I</span>Wprowadzenie do procesu</div>

<h2 id="s1">§ Proces IDCC: cel, zakres i podział na grupy</h2>
<h3>§ Cel dokumentu</h3>
<p>Dokument opisuje przebieg procesu IDCC z perspektywy PSE jako TSO regionu Core.
Zakres obejmuje cztery etapy:</p>
<ol>
<li>dane wejściowe dostarczane przez PSE,</li>
<li>walidację indywidualną domeny Flow-Based,</li>
<li>walidację domeny ATC,</li>
<li>publikację ograniczeń alokacyjnych i finalnych zdolności NTC.</li>
</ol>
<p>Dla każdej fazy podano trzy warstwy informacji:</p>
<ul>
<li><strong>Czynność automatyczna (A)</strong>: co wykonuje system, bez udziału dyspozytora.</li>
<li><strong>Czynność dyspozytorska (D)</strong>: co dyspozytor kontroluje i w jakim stanie
pulpitu kontrola jest zaliczona.</li>
<li><strong>Czynność fallbackowa (F)</strong>: warunek uruchomienia i działanie naprawcze,
gdy automat nie dostarczy pliku.</li>
</ul>

<h3>§ Zakres iteracji i podział na grupy</h3>
<p>Dokument dzieli proces na <strong>dwie grupy o odrębnych procedurach</strong>. Grupę I stanowi
iteracja dzienna IDCC(a), grupę II cztery iteracje śróddzienne o wspólnym przebiegu.</p>
<table class="ref">
<thead><tr><th>Grupa</th><th>Iteracja</th><th>Prefiks kodów</th><th>Liczba TS</th><th>Doba</th>
<th>Status</th></tr></thead>
<tbody>
<tr><td><strong>I</strong> (rozdz. <a href="#s4">4</a>)</td><td><strong>IDCC(a)</strong></td>
<td><code>FID1-###</code></td><td>24</td><td>D-1</td>
<td>aktywna — własny pulpit i własna procedura</td></tr>
<tr><td rowspan="4"><strong>II</strong> (rozdz. <a href="#s5">5</a>)</td>
<td><strong>IDCC(b)</strong> / ID2</td><td><code>FID2-###</code></td><td>24</td><td>D-1 (wieczór)</td>
<td>aktywna — wzorzec uniwersalny</td></tr>
<tr><td><strong>IDCC(c)</strong> / ID3C</td><td><code>FID3C-###</code></td><td>18</td><td>D (noc)</td>
<td>aktywna — wzorzec uniwersalny</td></tr>
<tr><td><strong>IDCC(d)</strong> / ID3</td><td><code>FID3-###</code></td><td>12</td><td>D (rano)</td>
<td>aktywna — wzorzec uniwersalny</td></tr>
<tr><td><strong>IDCC(e)</strong></td><td><code>FID3-###</code> (wariant)</td><td>—</td><td>D</td>
<td>planowana (warianty czasowe A/B) — proces nieuruchomiony operacyjnie; obsługa identyczna
jak IDCC(d)</td></tr>
</tbody></table>

<div class="callout"><strong>Zasada dokumentu.</strong> Iteracje <strong>IDCC(b), IDCC(c), IDCC(d)
i IDCC(e)</strong> mają identyczną strukturę pod-procesów i identyczne zestawy stanów kafelków.
Różnice ograniczają się do trzech parametrów:
<ul>
<li>prefiks kodu pliku (FID2 / FID3C / FID3),</li>
<li>liczba timestampów w dobie (24 / 18 / 12),</li>
<li>godziny bramek TET i CET.</li>
</ul>
Przebieg grupy II opisano zatem <strong>raz</strong>, jako wzorzec na
<strong>uniwersalnym pulpicie FIDx</strong>, gdzie <code>x</code> zastępuje numer iteracji.
Godziny podano przy każdej fazie w rozbiciu na iteracje, a komplet bramek zebrano w macierzy
(<a href="#s2-czasy">rozdz. 2.4</a>). <strong>IDCC(a) opisano osobno</strong>
(<a href="#s4">rozdz. 4</a>), bo ma inny zestaw plików i inną procedurę.</div>

{shots(['screens/nor/image5.png', 'screens/nor/image1.png'], {
    'screens/nor/image5.png': 'Przepływ danych między systemami: Connector 2.0, Perun4V, MinIO, sFTP',
    'screens/nor/image1.png': 'Mapa etapów procesu FBA z zaznaczonym krokiem walidacji domeny'})}

<h3>§ Rola i odpowiedzialność dyspozytora</h3>
<ul>
<li>Proces jest w przeważającej części <strong>automatyczny</strong>. Dyspozytor
<strong>monitoruje</strong> kafelki na pulpicie CCM i <strong>reaguje</strong>, gdy automat
nie dostarczy pliku w oknie TET/CET.</li>
<li><strong>TET (Target End Time)</strong>: limit wysłania pliku. Po przekroczeniu TET uruchom
działania backupowe.</li>
<li><strong>CET (Critical End Time)</strong>: termin ostateczny. Niedotrzymanie CET grozi
decouplingiem rynku dla danej doby.</li>
<li>PSE odpowiada, wspólnie z TSO po drugiej stronie granicy, za poprawność zdolności wgranych
na granicach 50Hertz–PSE, CEPS–PSE i SEPS–PLC.</li>
<li>⚠ <strong>Każde ryzyko zgłoś do: CIZ, WPO, PSE-I (PSE Innowacje).</strong></li>
</ul>

{render_role()}

<h3>§ Źródła</h3>
<p>Wykaz dokumentów źródłowych, ich wersji i miejsca, w którym ich treść znalazła się w tej
procedurze, prowadzi <a href="#karta-zrodla">karta dokumentu</a>.</p>

<h2 id="bpd">§ Kontekst procesu: Business Process Description</h2>
<div class="lead"><p>Wyciąg z opisu procesu Core IDCC, ograniczony do kroków istotnych dla PSE.</p>
<ul class="kv">
<li><b>Zakres rozdziału:</b> geneza plików, czyli dlaczego każdy z nich powstaje.</li>
<li><b>Poza zakresem:</b> czynności operacyjne, opisane w rozdziale <a href="#s4">4</a>
dla IDCC(a) i <a href="#s5">5</a> dla IDCC(b)–(e).</li>
</ul></div>
{shots(['screens/nor/image5.png', 'screens/bup/image24.png', 'screens/bup/image58.png'], {
    'screens/nor/image5.png': 'Przepływ danych między systemami w kolejnych krokach procesu',
    'screens/bup/image24.png': 'Architektura wymiany danych walidacji: CN2, MinIO, CCM, Perun4V',
    'screens/bup/image58.png': 'Architektura procedury IVA Backup, kroki 1–12'})}
{FRAG_GLOS}
{FRAG_A}
{FRAG_BCD}

<div class="part" id="cz2"><span>Część II</span>Definicje</div>

<h2 id="s2">§ Pulpit dyspozytorski: układ i język</h2>
<h3 id="s2-uklad">§ Układ pulpitu IDCC(a)</h3>
<p>Pulpit dyspozytorski przedstawia proces jako listę <strong>przepływów</strong> pogrupowanych
w <strong>obszary</strong>. Każdy wiersz to jeden plik lub agregat. Kolumny po prawej stronie to
<strong>kanały</strong>, w których dokument jest śledzony.</p>
<p>Zacznij od iteracji dziennej. IDCC(a) ma pulpit najkrótszy: bez paczki do Perun4V i bez pliku
IVA FBA, z jednym zestawem godzin podanym wprost. Ekrany pulpitu i procedura tej grupy: rozdz.
<a href="#s4">4</a>.</p>
{render_pulpit(PULPIT_A, universal=False, times=True)}
{shot('screens/pulpit/pulpit-idcc-a.png')}

<h3 id="s2-uklad-be">§ Układ pulpitu IDCC(b)–(e)</h3>
<p>Iteracje śróddzienne mają jeden wspólny układ, obszerniejszy o walidację domeny FBA i paczki
do Perun4V. Poniżej pełny układ w postaci uniwersalnej; podstaw <code>x</code> zgodnie z rozdz.
<a href="#s2-podst">2.3</a>. Procedura tej grupy: rozdz. <a href="#s5">5</a>.</p>
{render_pulpit(PULPIT, universal=True, times=True)}
{shots(['screens/ccm/ccm-015.png', 'screens/ccm/ccm-098.png'])}
<div class="note"><strong>Jak czytać tabelę:</strong>
<ul>
<li>▲ oznacza wiersz agregatu, rozwijanego na pulpicie; wiersze wcięte to jego składowe.</li>
<li>Zielony znacznik w kolumnie kanału oznacza, że pozycja jest w tym kanale
<strong>monitorowana</strong>; pusta komórka oznacza, że kanał nie dotyczy tej pozycji.</li>
<li>Wartości <code>gg:mm</code> i <code>n</code> zależą od iteracji; odczytaj je z
<a href="#s2-czasy">macierzy TET/CET</a>.</li>
</ul></div>
<div class="note"><strong>Pozycja występująca tylko w IDCC(b):</strong> wiersz
<strong>24 modele IGM (<code>DACF_IGM_UCT</code>)</strong> w obszarze „Dane wejściowe Initial TSO
receiving", monitorowany w kolumnie <em>sFTP/ZP wysł.</em> (TET 20:00 / CET 20:19). Odpowiada
za eksport indywidualnych modeli sieci do RCC.</div>

<h4>Znaczenie kolumn (kanałów)</h4>
<table class="ref">
<thead><tr><th>Kolumna</th><th>Co potwierdza</th><th>Typowe przyczyny braku potwierdzenia</th></tr></thead>
<tbody>
<tr><td><strong>CCtool wysł.</strong></td><td>Plik dotarł do Core CC Tool (kanał ECP/EDX lub upload).</td>
<td>Awaria Connector 2.0 / ECP-EDX; brak pliku u źródła (Kreator, ZP).</td></tr>
<tr><td><strong>CCtool zwalid.</strong></td><td>Core CC Tool zwrócił potwierdzenie ACK po walidacji.</td>
<td>ACK negatywny (kody 20/21/30), timeout ACK, „Błąd procesu".</td></tr>
<tr><td><strong>MinIO</strong></td><td>Plik znajduje się w repozytorium MinIO (bucket <code>perun/</code>
lub <code>cca/</code>).</td><td>Connector 2.0 nie skopiował pliku; brak dostępu do MinIO.</td></tr>
<tr><td><strong>sFTP/ZP wysł.</strong></td><td>Plik/paczka został przekazany kanałem sFTP
(do Perun4V, do XBID) lub wysłany z aplikacji ZP.</td>
<td>Awaria sFTP; paczka niekompletna; brak wersji w ZP.</td></tr>
</tbody></table>

<h3 id="s2-podst">§ Podstawienie iteracji: jak czytać kod FIDx</h3>
<p>Kod uniwersalny zamienia się na kod rzeczywisty przez podstawienie prefiksu:</p>
<table class="ref">
<thead><tr><th>Iteracja</th><th>Podstawienie <code>FIDx-</code></th><th>Podstawienie <code>IDx</code></th>
<th>Przykład: IVA</th><th>Przykład: paczka</th></tr></thead>
<tbody>
<tr><td>IDCC(b)</td><td><code>FID2-</code></td><td><code>ID2</code></td><td><code>FID2-710</code></td>
<td><code>PERUN_ID2</code></td></tr>
<tr><td>IDCC(c)</td><td><code>FID3C-</code></td><td><code>ID3C</code></td><td><code>FID3C-710</code></td>
<td><code>PERUN_ID3C</code></td></tr>
<tr><td>IDCC(d)</td><td><code>FID3-</code></td><td><code>ID3</code></td><td><code>FID3-710</code></td>
<td><code>PERUN_ID3</code></td></tr>
<tr><td>IDCC(e)</td><td><code>FID3-</code> (wariant)</td><td><code>ID3</code></td><td>—</td><td>—</td></tr>
<tr><td>IDCC(a)</td><td><code>FID1-</code></td><td><code>ID1</code></td>
<td>n/d (brak IVA FBA)</td><td>n/d (brak paczki Perun)</td></tr>
</tbody></table>
<p class="note">Plik środków zaradczych występuje pod kodami <code>XID_RA</code> (IDCC(b)),
<code>XID3C_RA</code> (IDCC(c)) i <code>XID3_RA</code> (IDCC(d)). W dokumencie zapisywany
jest uniwersalnie jako <code>XIDx_RA</code>.</p>

<h4 id="s2-realne">Podstawienie na rzeczywistym pulpicie</h4>
<p>Te same sekcje pulpitu w ujęciu rzeczywistym, iteracja po iteracji. Porównaj kody i bramki
z tabelą uniwersalną powyżej: układ wierszy jest identyczny, zmienia się prefiks kodu
i zestaw godzin.</p>
{shots(['screens/pulpit/pulpit-idcc-b.png', 'screens/pulpit/pulpit-idcc-c.png',
        'screens/pulpit/pulpit-idcc-d.png', 'screens/pulpit/pulpit-ida3.png'])}

<h3 id="s2-profile">§ Profile kolumn: które kanały dotyczą której pozycji</h3>
<p>Profil określa zestaw kolumn monitorowanych dla danej pozycji, a tym samym liczbę możliwych
kombinacji stanów.</p>
<table class="ref">
<thead><tr><th>Profil</th><th>Kolumny</th><th>Stosowany dla</th></tr></thead>
<tbody>
<tr><td><strong>2CCT</strong></td><td>CCtool wysł. + CCtool zwalid.</td>
<td>GLSK (FIDx-607), CBCORA (FIDx-617), AC (FIDx-831), ATC Based Validation (FIDx-928), MD250 (FID1-250)</td></tr>
<tr><td><strong>3COL</strong></td><td>CCtool wysł. + CCtool zwalid. + MinIO</td>
<td>IVA (FIDx-710)</td></tr>
<tr><td><strong>2MS</strong></td><td>MinIO + sFTP/ZP wysł.</td>
<td>Paczki ZIP: PERUN_IDx, PERUN_IDx_ATC</td></tr>
<tr><td><strong>MIN</strong></td><td>tylko MinIO</td>
<td>Składowe paczek (610, 620, 632, 645, 657, 659, 665, 701, 701_ATC, 882, XIDx_RA), IVA Backup, IVA_ATC</td></tr>
<tr><td><strong>SFTP</strong></td><td>tylko sFTP/ZP wysł.</td>
<td>Final Intraday NTC (FIDx-921), Raporty z Perun (RAP_PERUN_IDx), 24 modele IGM (DACF_IGM_UCT)</td></tr>
</tbody></table>
<details class="gal"><summary>Pełne macierze stanów wg profili (3COL, 2CCT, 2MS, MIN, SFTP)</summary>
{PROFILE_HTML}</details>

<h2 id="s2-legenda">§ Legenda kafelków</h2>
{render_legend()}
{shots(['screens/ccm/ccm-017.png'])}
<p class="iconshead">Ikony i oznaczenia w rozmiarze rzeczywistym (wycinki z pulpitu):</p>
{iconstrip(['screens/ccm/ccm-085.png', 'screens/ccm/ccm-088.png', 'screens/ccm/ccm-142.png',
            'screens/ccm/ccm-117.png', 'screens/bup/image31.png', 'screens/bup/image38.png',
            'screens/bup/image42.png'])}
<h4>Przykłady odczytu wierszy pulpitu</h4>
<p>Rzeczywiste wiersze pulpitu w różnych stanach, do porównania podczas dyżuru. Pełne zestawy
kombinacji dla każdej pozycji zebrano w <a href="#stany">katalogu stanów</a>.</p>
{shots(['screens/ccm/ccm-052.png', 'screens/ccm/ccm-053.png', 'screens/ccm/ccm-054.png',
        'screens/ccm/ccm-055.png', 'screens/ccm/ccm-056.png'])}

<h2 id="s2-czasy">§ Bramki czasowe TET/CET i harmonogram HLBP</h2>
<p>Jedna macierz zastępuje trzy osobne pulpity. Wartości w formacie <code>TET / CET</code>.</p>
{render_times_matrix()}
<div class="callout"><strong>Wartości operacyjne (Procedura skrócona v4.1).</strong>
Stosuj je przy rozbieżności z draftem HLBP:
<ul>
<li>Paczka FBA+ATC: <strong>20:32 / 21:09</strong> (b), <strong>02:57 / 03:27</strong> (c),
<strong>08:28 / 09:02</strong> (d).</li>
<li>IVA FBA: <strong>21:33 / 22:11</strong> (b), <strong>04:04 / 04:36</strong> (c),
<strong>09:34 / 10:09</strong> (d).</li>
<li>Deadline XBID: <strong>21:45</strong> (b), <strong>04:30</strong> (c),
<strong>09:45</strong> (d), <strong>15:00 (maks. 17:20)</strong> (a).</li>
<li>IVA BACKUP v1 / v2+: ~20:25 / ~20:45 (b), ~03:00 / ~03:30 (c), ~09:00 / ~09:30 (d).</li>
<li><strong>Okno walidacji: 40 min, zawsze co najmniej 25 min.</strong></li>
</ul></div>

{shots(['screens/nor/image1.png', 'screens/bup/image2.png'], {
    'screens/nor/image1.png': 'Mapa etapów procesu FBA z zaznaczonym krokiem walidacji domeny',
    'screens/bup/image2.png': 'Ta sama mapa etapów ze ścieżką backupową BUP_03'})}
{FRAG_HARM}

<h2 id="maski">§ Identyfikatory: maski plików, numery komunikatów i ścieżki</h2>
<p class="lead">Dane referencyjne do ręcznej obsługi plików (źródło: QuickRef, Procedura skrócona
v4.1, HLBP CCCt 4.2).</p>
{FRAG_MASKI}

<h3 id="opisy-plikow">§ Opisy plików per typ i profil pulpitu</h3>
<div class="lead"><p>Co zawiera każdy plik, skąd pochodzi i którymi kafelkami jest reprezentowany
na pulpicie. Wpis prowadzony jest na kodzie uniwersalnym, więc obowiązuje dla wszystkich iteracji.</p>
<ul class="kv">
<li><b>Układ:</b> pięć grup według profilu pulpitu, od plików wysyłanych do modeli wejściowych.</li>
<li><b>Kod:</b> odsyła do karty stanów tego pliku w rozdz. <a href="#stany">16</a>.</li>
<li><b>Źródło:</b> odsyła do definicji narzędzia w rozdz. <a href="#narzedzia">18</a>.</li>
</ul></div>
{OPISY_PLIKOW}

<div class="part" id="cz3"><span>Część III</span>Przebieg normalny</div>

<h2 id="s6">§ Przebieg nominalny iteracji</h2>
{FRAG_NOMINAL}

<h2 id="s3">§ Obsługa CCM: czynności ręczne krok po kroku</h2>
<div class="lead"><p>Katalog operacji wykonywanych przez dyspozytora na pulpicie CCM.</p>
<ul class="kv">
<li><b>Zakres:</b> pojedyncze operacje w interfejsie, opisane krok po kroku, z ekranami.</li>
<li><b>Powiązanie:</b> odwołują się do nich fallbacki z rozdziału <a href="#s4">4</a>
(IDCC(a)) i <a href="#s5">5</a> (IDCC(b)–(e)).</li>
<li><b>Źródło:</b> Instrukcja Użytkownika obsługującego proces ID, wersja 2.6 z 24.03.2026
(aplikacja CCM 1.0.15.2), przepisana na kroki dyspozytorskie; mapa pokrycia zamyka rozdział.</li>
</ul></div>
{render_ccm_actions()}
<h3 id="ccm-instrukcja">§ Instrukcja użytkownika CCM: pełna treść</h3>
<div class="lead"><p>Podręcznik użytkownika aplikacji Capacity Calculation Monitoring, przepisany
w całości. Rozstrzyga w sprawach obsługi aplikacji, których powyższe czynności nie opisują:
komunikaty walidacyjne, wyjątki ACK, powiadomienia, ustawienia widoku, wysyłka po CET.</p>
<ul class="kv">
<li><b>Kiedy sięgać:</b> aplikacja zachowuje się inaczej niż w opisie czynności albo zwraca
komunikat, którego nie ma w procedurze.</li>
<li><b>Kody błędów wysyłki i pobrania:</b> na końcu, w tabelach komunikatów walidacyjnych.</li>
<li><b>Ekrany:</b> stoją tam, gdzie w oryginale; podpis z instrukcji poprzedza opis z inwentarza.</li>
</ul></div>
<details class="gal"><summary>Rozwiń pełną instrukcję użytkownika CCM (rozdziały 1–7)</summary>
{INSTRUKCJA_CCM}</details>

<h3 id="ccm-pokrycie">Pokrycie instrukcji użytkownika CCM</h3>
<p>Przycisk <strong>Pomoc</strong> na pulpicie otwiera 50-stronicową „Instrukcję Użytkownika
obsługującego proces ID" w wersji <strong>2.6 z 24.03.2026</strong> (aplikacja CCM 1.0.15.2).
Każdy jej rozdział ma odpowiednik w tej procedurze, podany niżej.</p>
{render_ccm_coverage()}

<h2 id="s4">§ Grupa I: IDCC(a), iteracja dzienna</h2>
<div class="lead"><p>IDCC(a) prowadź według odrębnej procedury, na własnym pulpicie.</p>
<ul class="kv">
<li><b>Zadania PSE:</b> dostarcz ograniczenia alokacyjne, monitoruj zwrotny wynik walidacji ATC
i finalne NTC.</li>
<li><b>Zadanie warunkowe:</b> przy decouplingu SDAC dostarcz wyniki Shadow Auction.</li>
<li><b>Poza zakresem iteracji:</b> paczka do Perun4V i plik IVA FBA.</li>
<li><b>Godziny:</b> jeden zestaw bramek, podany wprost w tabelach faz.</li>
</ul></div>
<h3 id="s4-pulpit">§ Pulpit IDCC(a)</h3>
<p>Przypomnienie układu; znaczenie kolumn: rozdz. <a href="#s2-uklad">2.1</a>. Dalej fazy
w kolejności obszarów na pulpicie, każda otwarta tabelą bramek czasowych.</p>
{render_pulpit(PULPIT_A, universal=False, times=True)}
{shots(PULPIT_A_SHOTS, CAPS_A)}
{''.join(render_faza(f) for f in FAZY_A)}

<h2 id="s5">§ Grupa II: IDCC(b)–(e), iteracje śróddzienne</h2>
<div class="lead"><p>Cztery iteracje śróddzienne mają <strong>identyczną procedurę</strong>
i identyczne zestawy stanów kafelków, dlatego opisano je jednym wzorcem na uniwersalnym
pulpicie FIDx.</p>
<ul class="kv">
<li><b>Zawartość fazy:</b> czynności automatyczne (A), dyspozytorskie (D) i fallbackowe (F).</li>
<li><b>Kolejność faz:</b> zgodna z kolejnością obszarów na pulpicie.</li>
</ul></div>
<div class="callout"><strong>Jak korzystać ze wzorca:</strong>
<ul>
<li>Podstaw prefiks kodu: <code>FID2</code> dla IDCC(b), <code>FID3C</code> dla IDCC(c),
<code>FID3</code> dla IDCC(d) i IDCC(e).</li>
<li>Godziny odczytaj z tabeli <em>Bramki czasowe w tej fazie</em>, umieszczonej na początku każdej
fazy. Kolumny odpowiadają iteracjom; treść czynności jest wspólna.</li>
<li>IDCC(e) obsługuj identycznie jak IDCC(d); proces nie jest uruchomiony operacyjnie, a warianty
czasowe A/B nie zmieniają kolejności czynności.</li>
<li>Kody <code>ID2_x / ID3C_x / ID3_x</code> przy fallbackach to numery scenariuszy
z Business Process Description.</li>
</ul></div>
<h3 id="s5-pulpit">§ Pulpit iteracji śróddziennej</h3>
<p>Układ pulpitu w postaci uniwersalnej: rozdz. <a href="#s2-uklad-be">2.2</a>. Poniżej fazy
w kolejności obszarów na pulpicie; każda otwiera się tabelą bramek czasowych dla trzech iteracji.</p>
{shots(PULPIT_BE_SHOTS, CAPS_BE)}
{''.join(render_faza(f) for f in FAZY_BCD)}

<h2 id="walidacja">§ Walidacja domeny FBA (DA/LTA): przebieg operacyjny</h2>
{FRAG_WALID}
<h3 id="nor03">§ Procedura źródłowa NOR_03: tryb normalny (przepisana w całości)</h3>
<p class="note">Pełna treść FBA_TSO_NOR_03 v0.21 razem z ekranami, żeby dokument był kompletny
i nie odsyłał do pliku Word.</p>
<details class="gal"><summary>Rozwiń pełną treść procedury NOR_03</summary>
{NOR_HTML}</details>

<h3 id="bup03">§ Procedura źródłowa BUP_03: tryb backupowy (przepisana w całości)</h3>
<p class="note">Pełna treść FBA_TSO_BUP_03 v0.31 razem z ekranami: scenariusze awaryjne
F109 → F308, brak plików, awarie Connectora, ręczne uzupełnianie paczek i wysyłki backupowe.</p>
<details class="gal"><summary>Rozwiń pełną treść procedury BUP_03</summary>
{BUP_HTML}</details>

{gallery('Wszystkie ekrany z procedury NOR_03', 'screens/nor/',
         'Komplet materiału ilustracyjnego, także ujęcia niewykorzystane w treści powyżej.')}
{gallery('Wszystkie ekrany z procedury BUP_03', 'screens/bup/',
         'Komplet materiału ilustracyjnego, także ujęcia niewykorzystane w treści powyżej.')}

<div class="part" id="cz4"><span>Część IV</span>Ryzyka</div>

<h2 id="ryzyka">§ Ryzyka procesu IDCC</h2>
<h3 id="ukody">§ Ryzyka uniwersalne U01–U23: skorowidz</h3>
<div class="lead"><p>Kody U<i>xx</i> to uniwersalne nazwy ryzyk używane w całym dokumencie.</p>
<ul class="kv">
<li><b>Gdzie występują:</b> przy stanach kafelków (rozdz. <a href="#stany">7</a>), przy narzędziach
(rozdz. <a href="#narzedzia">10</a>) i w <a href="#mapa">mapie relacji</a>.</li>
<li><b>Zawartość wpisu:</b> odpowiadająca karta ryzyka R<i>xx</i> oraz scenariusz z dokumentów
walidacyjnych NOR/BUP.</li>
</ul></div>
{UKODY_HTML}
<h3 id="rkarty">§ Pełne karty ryzyk R01–R29</h3>
<div class="lead"><p>Karta ryzyka zawiera cztery elementy:</p>
<ul class="kv">
<li><b>Wpływ:</b> skutek dla procesu IDCC.</li>
<li><b>Procedura szczegółowa:</b> kolejne kroki postępowania.</li>
<li><b>Skrót:</b> ścieżka działania zapisana strzałkami.</li>
<li><b>Powiązania:</b> inne ryzyka i procedury.</li>
</ul></div>
{RISKS_HTML}
<h3 id="ryzyka-app">§ Ryzyka według aplikacji: skorowidz narzędziowy</h3>
<div class="lead"><p>Ta sama baza ryzyk ułożona według narzędzia, które odmówiło współpracy.
Wejście od strony objawu technicznego („nie loguję się do CCM", „Perun4V nie liczy"), a nie
od strony pliku.</p>
<ul class="kv">
<li><b>Kiedy używać:</b> awaria dotyczy narzędzia i obejmuje wiele plików naraz.</li>
<li><b>Zawartość wpisu:</b> opis objawu, wpływ na proces IDCC i reakcja dyspozytora.</li>
<li><b>Powiązania:</b> każdy wpis wskazuje kartę ryzyka R<i>xx</i>, kod U<i>xx</i>, procedurę
P<i>xx</i> i narzędzie N<i>xx</i>.</li>
<li><b>Zakres:</b> 32 ryzyka z 12 aplikacji, zagregowane z Procedury v5.2 §9 i z BUP DA.</li>
</ul></div>
{RYZYKA_APP}

<h2 id="ack">§ Kody ACK i komunikaty błędów</h2>
{ACK_HTML}
<h3>Błędy nazwy pliku przy wysyłce ręcznej</h3>
<table class="ref">
<thead><tr><th>Kod</th><th>Komunikat</th><th>Działanie</th></tr></thead>
<tbody>
<tr><td>39</td><td>Nieprawidłowa nazwa pliku: niezgodny kod FID</td>
<td>Sprawdź, czy nazwa zawiera właściwy kod iteracji (np. <code>FID2-657</code>, nie <code>FID3-657</code>).</td></tr>
<tr><td>40</td><td>Nieprawidłowa nazwa pliku: niezgodna data</td>
<td>Sprawdź datę w nazwie pliku (<code>rrrrmmdd</code>). Data musi odpowiadać wybranej dobie handlowej.</td></tr>
<tr><td>40</td><td>Backup version lower (IVA BACKUP)</td>
<td>Nie wysyłaj backupu z wersją niższą lub równą wersji IVA z Perun4V. Poczekaj na wyższą wersję z CCA.</td></tr>
</tbody></table>
{shots(['screens/ccm/ccm-123.png', 'screens/ccm/ccm-124.png', 'screens/ccm/ccm-149.png'])}

<h3 id="ccm-kody">Komunikaty walidacyjne aplikacji CCM (kody 20–75)</h3>
<div class="lead"><p>Komunikaty, którymi CCM odrzuca operację wykonywaną z pulpitu.</p>
<ul class="kv">
<li><b>Zakres:</b> porównanie plików LTA_PSE i F114, wysyłka backupowa, wysyłka i pobranie pliku,
status ręczny, wyświetlanie pulpitu.</li>
<li><b>Odczyt kodu:</b> numer pojawia się w komunikacie w rogu ekranu, razem z treścią błędu.</li>
<li><b>Kody ACK z CCCt</b> (tabela wyżej) to inny zbiór: dotyczą losu pliku po wysłaniu,
a nie samej operacji na pulpicie.</li>
</ul></div>
{render_ccm_kody()}


<div class="part" id="cz5"><span>Część V</span>Procedury awaryjne</div>

<h2 id="skorowidz">§ Skorowidz awaryjny: objaw → procedura</h2>
<div class="lead"><p>Wejście po objawie.</p>
<ul class="kv">
<li><b>Krok 1:</b> znajdź w kolumnie „Objaw" warunek, który widzisz na pulpicie.</li>
<li><b>Krok 2:</b> przejdź linkiem do procedury fallbackowej przy właściwej fazie.</li>
<li><b>Gdzie są pełne opisy:</b> przy fazach, w rozdziałach <a href="#s4">4</a>
i <a href="#s5">5</a>, razem z kontekstem iteracji.</li>
<li><b>Awarie walidacji domeny FBA:</b> osobna tabela niżej, bo objawy dotyczą narzędzi
(MinIO, Perun4V, Connector 2.0), a nie kafelka na pulpicie.</li>
</ul></div>
{shots(['screens/ccm/ccm-017.png'], {
    'screens/ccm/ccm-017.png': 'Legenda kolorów i oznaczeń kafelków, punkt wyjścia do rozpoznania objawu'})}
<h3 id="skorowidz-fazy">§ Objawy na pulpicie: fallbacki przy fazach</h3>
{render_skorowidz()}

<h3 id="skorowidz-fba">§ Awarie walidacji domeny FBA: scenariusze BUP_03</h3>
<p>Objawy z procedury backupowej walidacji domeny. Link prowadzi do scenariusza przepisanego
w rozdz. <a href="#bup03">11.2</a>; blok z pełną treścią rozwija się sam.</p>
{render_skorowidz_fba()}

<h2 id="awarie">§ Tryby zastępcze i scenariusze awaryjne</h2>
<div class="lead"><p>Tryby zastępcze i scenariusze awaryjne: IVA BACKUP, ERR-I, Process failed
oraz B1–B4.</p>
<ul class="kv">
<li><b>Układ opisu:</b> każdy scenariusz otwiera wycinek pulpitu ze stanami kafelków, które
realnie występują w katalogu stanów.</li>
<li><b>Kolejność czytania:</b> rozpoznaj stan na pulpicie, potem wykonaj kroki procedury.</li>
</ul></div>
{FRAG_AWARIE}

<h2 id="zasady">§ Zasady szczególne i dopuszczone działania backupowe</h2>
<div class="lead"><p>Rozdział przepisany z procedury IDCC v5.2, żeby ta procedura była kompletna
i nie odsyłała do innego pliku.</p>
<ul class="kv">
<li><b>Zakres:</b> zasady dla IVA BACKUP i dla toru ATC, katalog działań dopuszczonych w trybie
backupowym oraz mapowanie skróconych kodów scenariuszy używanych w katalogu stanów.</li>
<li><b>Powiązanie:</b> pełne karty ryzyk są w rozdziale <a href="#rkarty">12.2</a>, procedury
narzędziowe w rozdziale <a href="#procedury">17</a>.</li>
</ul></div>
{V52_IVA}
{V52_ATC}
{V52_BACKUP}
{V52_SCEN}

<h3 id="kreator">§ Ręczna generacja GLSK, CBCORA i RA w KreatorIDCF</h3>
<div class="lead"><p>Procedura backupowa dla IDCC(c), (d) i (e), uruchamiana, gdy skrypt Monitora
zgłosi błąd wysyłki. Przepisana w całości z instrukcji stanowiskowej.</p>
<ul class="kv">
<li><b>Kiedy stosować:</b> zadanie Monitora ma status BŁĄD, na przykład „GLSK: 24/24 NIE wysłany".</li>
<li><b>Efekt:</b> pliki <code>FIDx-607</code>, <code>FIDx-617</code> i <code>XIDx_RA</code>
opublikowane na MinIO i widoczne w CCM.</li>
</ul></div>
{KREATOR_HTML}

<h2 id="stany">§ Katalog stanów kafelków (uniwersalny, per kod FIDx)</h2>
<div class="lead"><p>Katalog kombinacji kafelków dla każdej pozycji pulpitu.</p>
<ul class="kv">
<li><b>Zawartość wpisu:</b> zestaw kafelków, kategoria działania, opis sytuacji, procedura awaryjna.</li>
<li><b>Zakres:</b> zestawy stanów są <strong>identyczne dla iteracji IDCC(b)/(c)/(d)</strong>,
dlatego katalog prowadzony jest na kodach uniwersalnych.</li>
<li><b>Obsługa:</b> kliknij pozycję, aby rozwinąć tabelę stanów.</li>
<li><b>Odczyt szybki:</b> nagłówek każdej pozycji podaje, ile stanów wpada w którą kategorię.
Kategorie <b>C</b> i <b>D</b> zawsze wymagają działania.</li>
</ul></div>
<h3 id="kat-legenda">§ Kategorie działania A–D</h3>
<div class="lead"><p>Każdy stan w katalogu ma przypisaną jedną kategorię. Kategoria rozstrzyga,
czy stan wymaga reakcji, zanim przeczytasz opis sytuacji.</p></div>
{render_kat_legend()}
<p class="note">Kategoria zależy wyłącznie od zestawu kafelków, więc odczytujesz ją wprost
z pulpitu. Ten sam zestaw kafelków przy tej samej pozycji zawsze daje tę samą kategorię.</p>
<p class="note">Procedury awaryjne w tabelach odwołują się do czterech operacji w CCM.
Ich ekrany powtórzono poniżej, aby nie wracać do rozdz. <a href="#s3">3</a>:</p>
{refshot('#c6')}
{refshot('#c9')}
{refshot('#c11')}
{refshot('#c12')}
{gallery('Rzeczywiste kafelki GLSK (FIDx-607): komplet zaobserwowanych stanów', 'screens_fid607/',
         'Materiał porównawczy: te same kombinacje kafelków, które opisano w tabelach poniżej, '
         'sfotografowane na pulpicie dla pozycji GLSK.')}
{render_state_cards()}
<h3 id="stany-831">§ Katalog stanów AC dla IDCC(a): FID1-831</h3>
<div class="lead"><p>Iteracja dzienna ma własny, pełny katalog 28 stanów pliku AC, z podziałem na
kategorie działania.</p>
<ul class="kv">
<li><b>Zakres:</b> wszystkie kombinacje kafelków CCTool wyśl. i CCTool zwalid. dla
<code>FID1-831</code>, wraz z oceną, czy wymagają procedury backupowej.</li>
<li><b>Źródło:</b> zestawienie zweryfikowane z Confluence i z dyspozytorem, przepisane tutaj
w całości.</li>
</ul></div>
<details class="gal"><summary>Rozwiń katalog 28 stanów AC (FID1-831)</summary>
{PRZYKLADY_831}</details>

<h3 id="stany-921">§ Katalog stanów Final Intraday NTC dla IDCC(a): FID1-921</h3>
<div class="lead"><p>Wynik iteracji dziennej: finalne NTC publikowane do XBID. Plik powstaje
centralnie w Core CC Tool, więc dyspozytor PSE monitoruje wyłącznie jego publikację.</p>
<ul class="kv">
<li><b>Zakres:</b> {LICZBA_921} stanów jedynej kolumny pulpitu dla <code>FID1-921</code>
(sFTP/ZP wysł.), profil SFTP, TET 14:45 / CET 14:55.</li>
<li><b>Brak fallbacku lokalnego:</b> PSE nie generuje NTC samodzielnie. Reakcją na stan
czerwony lub czarny jest zgłoszenie do <a href="#kontakty">CCC</a>, a nie wysyłka zastępcza.</li>
<li><b>Uzupełnienie:</b> karta uniwersalna <a href="#st-FIDx-921">FIDx-921</a> podaje same
kombinacje kafelków; ten katalog prowadzi przez ścieżkę postępowania dla każdej z nich.</li>
<li><b>Definicja pliku:</b> maska nazwy, budowa i wersjonowanie na końcu katalogu.</li>
</ul></div>
<details class="gal"><summary>Rozwiń katalog {LICZBA_921} stanów Final Intraday NTC (FID1-921)</summary>
{PRZYKLADY_921}</details>

<h2 id="procedury">§ Procedury P01–P06 i procedury narzędziowe</h2>
{PROC_HTML}

<div class="part" id="cz6"><span>Część VI</span>Materiały dyżurowe</div>

<h2 id="narzedzia">§ Narzędzia, kanały i kontakty</h2>
{TOOLS_HTML}
{KONTAKTY_HTML}

<h2 id="refer">§ Dane referencyjne</h2>
<h3 id="buckety">Buckety MinIO</h3>
{shots(['screens/bup/image64.png', 'screens_kreatoridcf/okno_postep.png'], {
    'screens/bup/image64.png': 'MinIO: zawartość bucketu wyjściowego z plikami do pobrania',
    'screens_kreatoridcf/okno_postep.png': 'Publikacja plików na MinIO: okno postępu'})}
{BUCKETS_HTML}
<h3 id="mapa">Mapa relacji narzędzie ↔ ryzyko ↔ procedura</h3>
{MATRIX_HTML}
<h3 id="todo">§ Rejestr kwestii otwartych</h3>
{render_rejestr()}

<h2 id="maile">§ Szablony maili Core ID</h2>
{FRAG_MAIL}

<h2 id="zapisy">§ Zapisy z dyżuru</h2>
{render_zapisy()}

<h2 id="check">§ Checklisty dyżuru i stickery</h2>
<h3 id="punkt">§ Obsługa procesu na punkcie: karta skrócona</h3>
<div class="lead"><p>Karta na stanowisko 5 i 6. Mieści się na jednej stronie i prowadzi przez dyżur
bez wchodzenia w szczegóły.</p>
<ul class="kv">
<li><b>Podział stanowisk:</b> 5 generuje i wysyła, 6 weryfikuje dostarczenie i zgłasza.</li>
<li><b>Reguła nadrzędna:</b> kolor kafelka wyznacza działanie. Kategorie stanów opisuje
rozdz. <a href="#stany">16</a>.</li>
<li><b>Po CET:</b> brak fallbacku lokalnego. Zostaje zgłoszenie i telefon.</li>
</ul></div>
{OBSLUGA_PUNKTU}
<h3 id="check-listy">§ Checklisty kontrolne</h3>
<p class="lead">Odhacz pozycję po sprawdzeniu jej w CCM. Strzałka przy pozycji prowadzi do miejsca
w procedurze, które opisuje daną kontrolę. Wypełniony wydruk checklisty dołącz do zapisów dyżuru
(<a href="#zapisy">rozdz. Zapisy</a>).</p>
<table class="ref form"><tbody>
<tr><th>Doba handlowa</th><td class="lin">&nbsp;</td><th>Iteracja</th><td class="lin">&nbsp;</td>
<th>Dyspozytor</th><td class="lin">&nbsp;</td><th>Godzina</th><td class="lin">&nbsp;</td></tr>
</tbody></table>
{render_checklisty()}
<div class="podpis"><span>Data i godzina zamknięcia checklisty</span><span>Podpis dyspozytora</span></div>
<h3 id="stickery">§ Stickery: krótkie kroki działania</h3>
<div class="lead"><p>Karty do wydruku i naklejenia przy stanowisku.</p>
<ul class="kv">
<li><b>Nawigacja:</b> każdy krok jest hiperłączem do właściwego miejsca w procedurze.</li>
<li><b>Wersja tekstowa:</b> ten sam wsad trafia do pliku <code>STICKERY_IDCC.md</code>.</li>
</ul></div>
{render_stickery()}


<footer>
<p><strong>PROCEDURA IDCC, TSO / PSE, {DOCVER}</strong> · wygenerowano {DOCDATE} ·
plik źródłowy generatora: <code>_build_procedura_v8.py</code></p>
<p>⚠ Każde ryzyko zgłoś do: <strong>CIZ, WPO, PSE-I (PSE Innowacje)</strong>.
Eskalacja procesowa: telefon do CCC/RCC wg listy operacyjnej.</p>
</footer>
"""

# ── numeracja rozdziałów i przeliczenie odwołań ───────────────────────────
# Nagłówki oznaczone „§" dostają numer wynikający z kolejności w dokumencie, a nie wpisany
# ręcznie: przestawienie rozdziału nie wymaga poprawiania numerów w treści ani w nawigacji.
NUMS = {}
_cnt = [0, 0]


def _numer(m):
    lvl, attrs, txt = m.group(1), m.group(2), m.group(3)
    if lvl == '2':
        _cnt[0] += 1
        _cnt[1] = 0
        n = str(_cnt[0])
    else:
        _cnt[1] += 1
        n = f'{_cnt[0]}.{_cnt[1]}'
    aid = re.search(r'id="([^"]+)"', attrs)
    if aid:
        NUMS[aid.group(1)] = n
    kropka = '.' if lvl == '2' else ''
    return f'<h{lvl}{attrs}>{n}{kropka} {txt}</h{lvl}>'


BODY = re.sub(r'<h([23])([^>]*)>§\s*(.*?)</h\1>', _numer, BODY, flags=re.S)
# § poza nagłówkami jest treścią („Procedura v5.2 §9"), więc sprawdzamy tylko nagłówki
assert not re.search(r'<h[23][^>]*>§', BODY), 'nieprzetworzony znacznik numeracji nagłówka'


def fix_refs(t):
    """Odwołanie w postaci linku o treści liczbowej dostaje aktualny numer rozdziału."""
    def r(m):
        href, txt = m.group(1), m.group(2)
        n = NUMS.get(href)
        if not n:
            return m.group(0)
        # podmieniamy pierwszą liczbę, nie pierwszy znak z klasy [0-9.]: inaczej
        # kropka w „rozdz." zostałaby zamieniona na numer („rozdz5 2.4")
        nowy = re.sub(r'\d+(?:\.\d+)?', n, txt, count=1)
        return f'<a href="#{href}">{nowy}</a>'
    return re.sub(r'<a href="#([^"]+)">((?:rozdz\.\s*)?\d+(?:\.\d+)?)</a>', r, t)


BODY = fix_refs(BODY)

# link o treści liczbowej wskazujący na nienumerowany nagłówek zostawiłby stary numer
_zle = [m.group(0) for m in re.finditer(r'<a href="#([^"]+)">(?:rozdz\.\s*)?\d+(?:\.\d+)?</a>', BODY)
        if m.group(1) not in NUMS]
assert not _zle, f'odwołania liczbowe do nienumerowanych celów: {_zle[:5]}'

# Skok do kotwicy wewnątrz zwiniętego <details> (62 kotwice: karty stanów, ryzyka NOR/BUP).
# Przeglądarka sama rozwija sekcję, ale przewija PRZED rozwinięciem, więc ląduje kilkadziesiąt
# tysięcy pikseli obok celu. Po rozwinięciu trzeba przewinąć drugi raz.
REVEAL_JS = """<script>
(function(){
  function reveal(){
    var id = decodeURIComponent(location.hash.slice(1));
    if(!id) return;
    var el = document.getElementById(id);
    if(!el) return;
    var zwiniete = false;
    for (var p = el.parentElement; p; p = p.parentElement)
      if (p.tagName === 'DETAILS' && !p.open) { p.open = true; zwiniete = true; }
    if (zwiniete || Math.abs(el.getBoundingClientRect().top) > innerHeight)
      requestAnimationFrame(function(){ el.scrollIntoView(); });
  }
  addEventListener('hashchange', reveal);
  addEventListener('DOMContentLoaded', reveal);
  addEventListener('load', reveal);
})();
</script>"""

COMMENTS = ''
_cw = ROOT / '_comments_widget.html'
if _cw.exists():
    COMMENTS = _cw.read_text(encoding='utf-8')
    # Widget kotwiczy komentarze przez hostId + indeks węzła. v7 i v8 mają inną strukturę,
    # więc wspólny klucz localStorage przenosiłby komentarze recenzenta na przypadkowe bloki.
    _key = f"idcc_{DOCVER.split('.')[0]}_comments"
    COMMENTS, _n = re.subn(r"var KEY='[^']+'", f"var KEY='{_key}'", COMMENTS)
    assert _n == 1, f'nie podmieniono klucza localStorage w widgecie komentarzy (trafień: {_n})'

# Skok do kotwicy schowanej w zwiniętym <details> (karty stanów, procedury źródłowe)
# nie działa w przeglądarkach innych niż Chrome, więc rozwijamy blok sami.
ROZWIJANIE = """<script>
(function(){
  function odsloc(id){
    var c = id && document.getElementById(id);
    if (!c) return;
    for (var w = c.parentElement; w; w = w.parentElement)
      if (w.tagName === 'DETAILS') w.open = true;
    c.scrollIntoView();
  }
  addEventListener('hashchange', function(){ odsloc(decodeURIComponent(location.hash.slice(1))); });
  addEventListener('DOMContentLoaded', function(){
    if (location.hash) odsloc(decodeURIComponent(location.hash.slice(1)));
  });
})();
</script>"""

HTML = f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Procedura IDCC — TSO / PSE {DOCVER}</title>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<nav class="side">{render_nav()}</nav>
<main>{BODY}</main>
</div>
{ROZWIJANIE}
{COMMENTS}
{REVEAL_JS}
</body>
</html>
"""

# ── styl inżynierski w tekstach importowanych ─────────────────────────────
# Formy przypuszczające i bezosobowe z katalogu stanów i Inwentarza zamieniamy na
# oznajmujące albo rozkazujące. Podmiana działa na gotowym HTML, źródła zostają bez zmian.
STYL_PUDLA = []
STYL = [
    ('komunikat statusu powinien się pojawić', 'komunikat statusu pojawia się'),
    ('status powinien się utrzymać krócej', 'status utrzymuje się krócej'),
    ('Kafelek IVA Backup powinien pokazać', 'Kafelek IVA Backup pokazuje'),
    ('Bez ZP nie można wykonać', 'Bez ZP nie da się wykonać'),
    ('po CET dograć nie można', 'po CET dogranie pliku jest niemożliwe'),
    ('czas oczekiwania można sprawdzić najeżdżając kursorem',
     'czas oczekiwania sprawdzisz, najeżdżając kursorem'),
    ('po najechaniu na znak zapytania można sprawdzić ile upłynęło czasu',
     'po najechaniu na znak zapytania sprawdzisz, ile upłynęło czasu'),
    ('Po weryfikacji można nadać', 'Po weryfikacji nadaj'),
    # transkrypcje NOR_03/BUP_03: zdania, w których sam tryb rozkazujący nie wystarczy
    ('Weryfikację prawidłowego przekazania', 'Prawidłowe przekazanie'),
    ('do CCA należy dokonać w CCM', 'do CCA zweryfikuj w CCM'),
    ('zeroBalanced w polu Value wpisać 20% oraz pole Justification uzupełnić uzasadnieniem',
     'zeroBalanced, w polu Value wpisz 20%, a pole Justification uzupełnij uzasadnieniem'),
    ('należy podczas ściągania IVA, ściągnąć ją w wersji wyższej',
     'podczas ściągania IVA pobierz ją w wersji wyższej'),
    ('należy ręcznie, za pomocą GUI Core CC Tool, wgrać plik z IVA',
     'wgraj plik z IVA ręcznie, za pomocą GUI Core CC Tool'),
    ('należy pliki wejściowe zawarte w Rozdziale 1.Wstęp, sekcja „II Dane wejściowe:”, '
     'omawianej procedury, ręcznie pobrać z\xa0platformy Core CC Tool i spakować w formacie *.zip',
     'pobierz ręcznie z platformy Core CC Tool pliki wejściowe wymienione w rozdziale 1. Wstęp, '
     'sekcja „II Dane wejściowe:”, i spakuj je w formacie *.zip'),
    ('należy w oknie jak poniżej na screeshot przy nazwie „F310 V □” wstawić numer wersji '
     'i kliknąć', 'w oknie pokazanym niżej przy nazwie „F310 V □” wstaw numer wersji i kliknij'),
    ('W CCM weryfikować należy również przekazanie',
     'W CCM weryfikuj również przekazanie'),
    # „należy:" zapowiadające listę czynności
    ('z systemem Core CC Tool należy:', 'z systemem Core CC Tool wykonaj:'),
    ('W przypadku niedostępności CCM należy:', 'W przypadku niedostępności CCM wykonaj:'),
    ('na który wykonujemy obliczenia weryfikować pojawienie się',
     ', na który wykonujemy obliczenia, weryfikuj pojawienie się'),
    ('w Perunie monitorować uruchomienie', 'w Perunie monitoruj uruchomienie'),
    ('Weryfikować otrzymanie raportów', 'Weryfikuj otrzymanie raportów'),
    # „należy" w zdaniu podrzędnym: tryb rozkazujący by je rozbił, więc przebudowa zdania
    ('wskazuje jakie akcje należy przeprowadzić w celu',
     'wskazuje akcje do wykonania w celu'),
    ('Lista plików, które należy pobrać znajduje się poniżej',
     'Lista plików do pobrania znajduje się poniżej'),
    ('Należy pamiętać, że po wprowadzeniu ręcznym do CCTool-a należy zmienić status',
     'Pamiętaj: po wprowadzeniu ręcznym do CCTool-a zmień status'),
    ('(patrz wyżej), należy „IVA BACKUP” pobrać z MinIO',
     '(patrz wyżej), pobierz „IVA BACKUP” z MinIO'),
    ('Core CC Tool-a) należy telefonicznie potwierdzić',
     'Core CC Tool-a) potwierdź telefonicznie'),
    ('został odrzucony to należy wykonać próbę ręcznego umieszczenia',
     'został odrzucony, wykonaj próbę ręcznego umieszczenia'),
    ('na MinIO należy LPM kliknąć na kafelek', 'na MinIO kliknij LPM na kafelek'),
    ('Tool-a należy telefonicznie potwierdzić', 'Tool-a potwierdź telefonicznie'),
    (', które uprzednio należy pobrać z CCCToola', ', pobrane wcześniej z CCCToola'),
    # „można" (możliwość) → wprost, co robi dyspozytor i gdzie to widzi
    ('Pojawienie się paczki można zweryfikować poprzez zapalenie się zielonego światełka',
     'Pojawienie się paczki potwierdza zielone światełko'),
    ('Można również monitorować samo przekazanie paczki do sFTP',
     'Przekazanie paczki do sFTP monitorujesz osobno'),
    ('Brakujące pliki można podejrzeć na platformie CCM',
     'Brakujące pliki podejrzysz na platformie CCM'),
    ('Wszystkie pliki można spakować ręcznie do formatu *.zip lub użyć do tego CCM przez '
     'wysyłkę brakującego pliku za pomocą funkcji Wyślij',
     'Wszystkie pliki spakuj ręcznie do formatu *.zip albo użyj do tego CCM, przez wysyłkę '
     'brakującego pliku funkcją Wyślij'),
    ('W tej kolumnie również można sprawdzić ile godzin zakończyło się niepowodzeniem',
     'W tej kolumnie sprawdzisz też, ile godzin zakończyło się niepowodzeniem'),
    ('Takie informacje można również sprawdzić w Core CC Toolu, poprzez wejście w zakładkę',
     'Takie informacje sprawdzisz też w Core CC Toolu, po wejściu w zakładkę'),
    ('Czynność tę można wykonać dopiero po uprzednim zweryfikowaniu',
     'Czynność tę wykonaj dopiero po zweryfikowaniu'),
    ('Alternatywnie można ręcznie wgrać plik IVA do CCCtoola',
     'Alternatywnie wgraj plik IVA do CCCtoola ręcznie'),
    ('W tym celu zalogować się do CCCToola', 'W tym celu zaloguj się do CCCToola'),
    # „powinien" (oczekiwanie) → tryb oznajmujący albo polecenie
    ('powinien być monitorowany i utworzenie tego pliku świadczy o prawidłowym działaniu',
     'monitoruj go, a jego utworzenie potwierdza prawidłowe działanie'),
    ('paczka powinna trafić do Perun4V gdzie powinny rozpocząć się obliczenia',
     'paczka trafia do Perun4V, gdzie rozpoczynają się obliczenia'),
    ('Status dokumentu, który chcemy wysłać powinien być inny niż czarny',
     'Status dokumentu, który wysyłamy, jest inny niż czarny'),
    ('Informacja o zastosowaniu DFP lub Spanning powinna zostać wysłana mailem',
     'Informacja o zastosowaniu DFP lub Spanning przychodzi mailem'),
    ('w której pojawiły się problemy powinno zapalić się żółte pole',
     'w której pojawiły się problemy, zapala się żółte pole'),
    ('na te godziny nie powinna zostać wyznaczona IVA', 'na te godziny IVA nie jest wyznaczana'),
    ('nie powinna zostać wyznaczona IVA na te godziny', 'IVA nie jest wyznaczana na te godziny'),
    ('wersja dokumentu powinna być o numerze co najmniej 2',
     'wersja dokumentu ma numer co najmniej 2'),
    ('powinien się pojawić status dokumentu czy został dostarczony',
     'pojawia się status dokumentu, czy został dostarczony'),
    ('Wewnątrz pliku powinna znajdować się F310 oraz raporty',
     'Wewnątrz pliku znajdują się F310 oraz raporty'),
    ('Wewnątrz pliku powinien znajdować się F310 oraz raporty',
     'Wewnątrz pliku znajdują się F310 oraz raporty'),
    ('Raporty powinny być dostarczone do ZP (RLTA) jak również na maila',
     'Raporty trafiają do ZP (RLTA), a także na maila'),
    ('i tam powinniśmy je zweryfikować jeżeli', 'i tam je zweryfikuj, jeżeli'),
    ('Po pewnym czasie powinniśmy otrzymać raport', 'Po pewnym czasie raport przychodzi'),
    ('Raporty LTA_CURTAILMENT powinny zostać wygenerowane i przesłane na adres',
     'Raporty LTA_CURTAILMENT powstają i trafiają na adres'),
    ('Działanie backupowe powinno być dobrane do miejsca awarii',
     'Działanie backupowe dobierz do miejsca awarii'),
    ('Po CET dograć już nie można', 'Po CET dogranie pliku jest już niemożliwe'),
    # bezokolicznik rozdzielony znacznikiem, więc nie widzi go zamiana na tekście węzła
    ('i opublikować je przez', 'i opublikuj je przez'),
    # literówki z transkrypcji dokumentów źródłowych
    ('możliowości', 'możliwości'),
    ('obliczeńń', 'obliczeń'),
    ('MnIO', 'MinIO'),
    ('Mesage Viewer', 'Message Viewer'),
    ('Sposób wgrania plików za pomocą CCM opisane zostało',
     'Sposób wgrania plików za pomocą CCM opisano'),
    # zakazy w wycinku v5.2: bezokolicznik po przeczeniu, poza zasięgiem reguły łańcucha
    ('NIE wysyłać backup z niższą wersją', 'NIE wysyłaj backupu z niższą wersją'),
    ('NIE wysyłać backupu', 'NIE wysyłaj backupu'),
    ('NIE wysyłać backup.', 'NIE wysyłaj backupu.'),
    ('NIE wysyłać ponownie bez weryfikacji', 'NIE wysyłaj ponownie bez weryfikacji'),
    ('NIE wysyłać ręcznie', 'NIE wysyłaj ręcznie'),
    ('NIE uruchamiać ręcznej wysyłki', 'NIE uruchamiaj ręcznej wysyłki'),
    ('Nie zastępować automatyki ręcznym menu', 'Nie zastępuj automatyki ręcznym menu'),
    ('Nie stosować fallbacku', 'Nie stosuj fallbacku'),
    ('od stronu narzędzia Core CCC Tool', 'od strony narzędzia Core CC Tool'),
    ('miedzy innymi', 'między innymi'),
    ('MinIo', 'MinIO'),
    ('Vertices_Map', 'Vertices_MAP'),
    ('niepowodzeniem co pokazano', 'niepowodzeniem, co pokazano'),
    ('CCCtoola', 'CCCToola'),
    # transkrypcja instrukcji użytkownika CCM: zdania opisowe, w których „można" i „powinien"
    # nie są poleceniem, więc tryb rozkazujący ich nie obejmuje
    ('Dobę biznesową można przełączać', 'Dobę biznesową przełączasz'),
    ('nie można odczytać zawartości ACK', 'nie da się odczytać zawartości ACK'),
    ('Monitorowanie plików po CET można wyłączyć', 'Monitorowanie plików po CET wyłączysz'),
    ('Status ten można ustawić dla dowolnego przepływu',
     'Status ten ustawisz dla dowolnego przepływu'),
    ('Kolumny, których wielkość można modyfikować podświetlają się',
     'Kolumny o modyfikowalnej szerokości podświetlają się'),
    ('W aplikacji CCM można ustalić czas przed TET', 'W aplikacji CCM ustalasz czas przed TET'),
    ('a w normalnym procesie oczekuje się że powinien już być',
     'a w normalnym procesie jest już oczekiwany'),
    # „należy" bez bezokolicznika (dalej idzie lista) i w zdaniu względnym: rozkaźnik nie wchodzi
    ('Aby zezwolić na wyświetlanie powiadomień należy:',
     'Aby zezwolić na wyświetlanie powiadomień:'),
    ('wraz z sugerowanym działaniem, które należy wykonać',
     'wraz z sugerowanym działaniem do wykonania'),
    ('Każde ryzyko należy zgłosić do', 'Każde ryzyko zgłoś do'),
]


# bezokolicznik → tryb rozkazujący 2. os. l. poj. („należy sprawdzić" → „sprawdź")
ROZKAZ = {
    'dodać': 'dodaj', 'dograć': 'dograj', 'dokonać': 'dokonaj', 'dostarczyć': 'dostarcz',
    'kliknąć': 'kliknij', 'monitorować': 'monitoruj', 'nacisnąć': 'naciśnij',
    'odczekać': 'odczekaj', 'odczytać': 'odczytaj', 'otworzyć': 'otwórz',
    'pamiętać': 'pamiętaj', 'pobrać': 'pobierz', 'poczekać': 'poczekaj',
    'podmienić': 'podmień', 'poinformować': 'poinformuj', 'ponowić': 'ponów', 'opublikować': 'opublikuj',
    'porównać': 'porównaj', 'postąpić': 'postąp', 'postępować': 'postępuj',
    'potwierdzić': 'potwierdź', 'powtórzyć': 'powtórz', 'przejść': 'przejdź',
    'przekazać': 'przekaż', 'przeprowadzić': 'przeprowadź', 'przerwać': 'przerwij',
    'przesunąć': 'przesuń', 'przesłać': 'prześlij', 'przygotować': 'przygotuj',
    'przywrócić': 'przywróć', 'skorzystać': 'skorzystaj', 'spakować': 'spakuj',
    'sprawdzić': 'sprawdź', 'spróbować': 'spróbuj', 'udostępnić': 'udostępnij',
    'upewnić': 'upewnij', 'uruchomić': 'uruchom', 'ustalić': 'ustal', 'ustawić': 'ustaw',
    'usunąć': 'usuń', 'uzgodnić': 'uzgodnij', 'uzupełnić': 'uzupełnij', 'wejść': 'wejdź',
    'weryfikować': 'weryfikuj', 'wgrać': 'wgraj', 'wpisać': 'wpisz',
    'wprowadzić': 'wprowadź', 'wstawić': 'wstaw', 'wybrać': 'wybierz',
    'wygenerować': 'wygeneruj', 'wykonać': 'wykonaj', 'wypełnić': 'wypełnij',
    'wysłać': 'wyślij', 'zakończyć': 'zakończ', 'zalogować': 'zaloguj',
    'zamknąć': 'zamknij', 'zapisać': 'zapisz', 'zaproponować': 'zaproponuj',
    'zastosować': 'zastosuj', 'zaznaczyć': 'zaznacz', 'załadować': 'załaduj',
    'zgłosić': 'zgłoś', 'zignorować': 'zignoruj', 'zmienić': 'zmień',
    'zweryfikować': 'zweryfikuj', 'zwrócić': 'zwróć', 'ściągnąć': 'ściągnij',
    # czasowniki z telegraficznych łańcuchów kroków („→ pobrać → wysłać")
    'najechać': 'najedź', 'podbić': 'podbij', 'poprawić': 'popraw', 'pozyskać': 'pozyskaj',
    'rozwinąć': 'rozwiń', 'wysyłać': 'wysyłaj', 'oczekiwać': 'oczekuj',
    'uruchamiać': 'uruchamiaj', 'stosować': 'stosuj', 'zastępować': 'zastępuj',
}

# „należy" w zdaniu podrzędnym opisuje wymóg, a nie polecenie do wykonania teraz
# („pamiętaj, że … należy zmienić"), więc tryb rozkazujący by je rozbił.
_PODRZEDNE = re.compile(r'\b(że|iż|aby|żeby|który|która|które|którym|któr\w+|jaki\w*)\b', re.I)
_BEZOSOB = re.compile(
    r'\b([Nn]ależy)((?:\s+[^\s.;:!?()]+){0,6}?)\s+(' + '|'.join(ROZKAZ) + r')\b')
# dalsze człony wyliczenia po już zamienionym czasowniku („…, a następnie kliknąć Apply")
_SPOJNIK = re.compile(
    r'(,|\bi\b|\boraz\b|\blub\b|\balbo\b|\bnastępnie\b|\bpo czym\b)'
    r'((?:\s+[^\s,.;:!?]+){0,4}?)\s+(' + '|'.join(ROZKAZ) + r')\b')
# „Aby <cel> należy [wtrącenie] <bezokolicznik>" → „Aby <cel>, <rozkaźnik> [wtrącenie]"
_CEL = re.compile(r'^(\s*(?:Aby|Żeby)\b[^.;:!?]*?),?\s+należy'
                  r'((?:\s+[^\s.;:!?()]+){0,4}?)\s+(' + '|'.join(ROZKAZ) + r')\b')
# bezokolicznik po tych słowach jest dopełnieniem innego czasownika, nie poleceniem
_RZADZI = re.compile(r'\b(aby|żeby|by|w celu|sprób\w+|można|może|mogą|musi|trzeba|warto|'
                     r'wystarczy|umożliwia|pozwala|zamiast|bez)\b', re.I)
# krok łańcucha telegraficznego: „→ pobrać", „Działanie: rozwinąć", „Rozwinąć agregat → …"
_STRZALKA = re.compile(r'((?:→|Działanie:|\()\s*(?:ręcznie\s+|niezwłocznie\s+|ponownie\s+|'
                       r'[Nn][Ii][Ee]\s+)?)('
                       + '|'.join(ROZKAZ) + r')\b')
_KROK1 = re.compile(r'^(\s*)(' + '|'.join(w.capitalize() for w in ROZKAZ) + r')\b')


def _rozkaz(t):
    """„należy [wtrącenie] <bezokolicznik>" → „<rozkaźnik> [wtrącenie]".

    Kolejność wtrącenia zostaje, przesuwa się tylko czasownik na początek, więc
    zdanie zachowuje sens („należy w polu X wpisać numer" → „wpisz w polu X numer").
    Dalsze człony wyliczenia odmieniamy w miejscu, bo zdanie po zamianie pierwszego
    czasownika nie ma już czym rządzić bezokolicznikiem („…, a następnie kliknąć").
    """
    wynik = []
    # separatory zdań zostają w wyniku (grupa przechwytująca), żeby podział nie ruszał
    # białych znaków w źródle HTML
    for zdanie in re.split(r'((?<=[.!?])\s+)', t):
        # zdanie celowe otwierające zdanie nie blokuje rozkaźnika, w odróżnieniu od zdania
        # względnego, które blokuje go słusznie („pliki, które należy pobrać”). Instrukcja
        # użytkownika CCM pisze tak konsekwentnie: „Aby zamknąć okno należy kliknąć Zamknij”.
        zdanie = _CEL.sub(lambda m: f'{m.group(1)}, {ROZKAZ[m.group(3)]}{m.group(2)}', zdanie)
        nowe = _BEZOSOB.sub(lambda m: _zamien(zdanie, m), zdanie)
        if '→' in zdanie or 'Działanie:' in zdanie:  # łańcuch kroków: każdy człon to polecenie
            nowe = _STRZALKA.sub(lambda m: m.group(1) + ROZKAZ[m.group(2)], nowe)
            nowe = _KROK1.sub(lambda m: m.group(1) + ROZKAZ[m.group(2).lower()].capitalize(), nowe)
        if nowe != zdanie:
            nowe = _SPOJNIK.sub(
                # wtrącenie z „należy" albo ze spójnikiem podrzędnym otwiera nowe zdanie
                # składowe („…, które uprzednio należy pobrać"), a nie kolejny człon wyliczenia
                lambda m: m.group(0) if (_RZADZI.search(m.group(2))
                                         or _PODRZEDNE.search(m.group(2))
                                         or 'należ' in m.group(2))
                else f'{m.group(1)}{m.group(2)} {ROZKAZ[m.group(3)]}', nowe)
        wynik.append(nowe)
    return ''.join(wynik)


def _zamien(zdanie, m):
    przed = zdanie[:m.start()]
    # ostatnie zdanie podrzędne przed „należy": tryb rozkazujący byłby błędem
    klauzula = re.split(r'[.;:!?]|(?<=[a-ząćęłńóśźż]),\s', przed)[-1]
    if _PODRZEDNE.search(klauzula):
        return m.group(0)
    czas = ROZKAZ[m.group(3)]
    if m.group(1)[0] == 'N':
        czas = czas[0].upper() + czas[1:]
    return czas + m.group(2)


def styl(h):
    trafienia = 0
    for a, b in STYL:
        h, n = re.subn(re.escape(a), b, h)
        if not n:                       # wzorzec rozminął się ze źródłem, poprawka przepada
            STYL_PUDLA.append(a)
        trafienia += n
    # przecinek przed zdaniem podrzędnym: „sprawdź czy" → „sprawdź, czy"
    h, n = re.subn(r'\b(sprawdź|sprawdzić|zweryfikuj|potwierdź|oceń|ustal|odczytaj|upewnij się)'
                   r'\s+(czy|że)\b', r'\1, \2', h, flags=re.I)
    return h, trafienia + n


# odesłania do starej procedury zamieniamy na odesłania wewnętrzne, bo treść jest już tutaj
_ROZDZ = {'zasady': NUMS.get('zasady'), 'stany-831': NUMS.get('stany-831')}
_ODES = [
    (r'HTML §8\.9', f'<a href="#N05">Connector 2.0</a>'),
    # cytat z dokumentu źródłowego: odesłanie proweniencyjne, nie nawigacyjne
    (r'HTML §10\.1\.1', 'Procedura v5.2 §10.1.1'),
    (r'\(?HTML §[\d.]+[^,;.)<]{0,34}\)?',
     f'<a href="#zasady">rozdz. {_ROZDZ["zasady"]}</a>'),
    (r'Przyklady_FID1-831\.md', f'<a href="#stany-831">rozdz. {_ROZDZ["stany-831"]}</a>'),
]


def _podmien_odeslania(t):
    for wzor, cel in _ODES:
        t = re.sub(wzor, cel, t)
    return t


# wycinek v5.2 niesie pogrubienia markdownu, których python-markdown tam nie widział
HTML, _bold_n = re.subn(r'\*\*(?!\s)([^*<>]{1,120}?)\*\*', r'<strong>\1</strong>', HTML)
HTML, _styl_n = styl(HTML)
HTML = on_plain_text(HTML, _rozkaz)   # transkrypcje NOR_03/BUP_03 mówią „należy X"
# interpunkcja z transkrypcji Worda: spacja przed przecinkiem/kropką, nbsp sklejony ze spacją
HTML = on_plain_text(HTML, lambda t: re.sub(r'(\S)[ \xa0]+([,.])(?=\s|$)', r'\1\2',
                                            re.sub(r'\xa0[ ]+|[ ]+\xa0', ' ', t)))
HTML, _kw_n = kwestie(HTML)  # znaki zapytania w treści → odsyłacz do rejestru kwestii
HTML = on_plain_text(HTML, _podmien_odeslania)
HTML = nodash(HTML)          # styl inżynierski: zero długich myślników w treści
# odwołania do karty A.4 → formularz zapisu (poza samym rozdziałem zapisów)
HTML = on_plain_text(HTML, lambda t: re.sub(
    r'\b([Kk]art[aęy]|karcie|karty|wpis) A\.4\b',
    lambda m: f'<a href="#karta-a4">{m.group(0)}</a>', t))
# w nagłówkach odsyłacz do siebie samego nie ma sensu: rozwijamy z powrotem
HTML = re.sub(r'(?is)(<h[1-6][^>]*>)(.*?)(</h[1-6]>)',
              lambda m: m.group(1) + re.sub(r'<a href="#karta-a4">(.*?)</a>', r'\1', m.group(2))
              + m.group(3), HTML)
# „telefon CCC" w opisach fallbacków → link do tabeli kontaktów (numer pod ręką)
HTML = on_plain_text(HTML, lambda t: re.sub(
    r'\btelefon (do )?CCC\b', lambda m: f'<a href="#kontakty">telefon {m.group(1) or ""}CCC</a>', t))
HTML = HTML.replace('<li>', '\n<li>').replace('</ul>', '\n</ul>').replace('</ol>', '\n</ol>')
OUT.write_text(HTML, encoding='utf-8')

# ── mapa dokumentu dla kroku PDF (spis treści, żywa pagina, zakładki) ─────
# Kolejność w pliku odpowiada kolejności w dokumencie, więc krok drukujący nie musi
# parsować HTML ani znać numeracji.
_MAPA = []
for _m in re.finditer(r'(?is)<h([23])[^>]*id="([^"]+)"[^>]*>(.*?)</h\1>', HTML):
    _txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', _m.group(3))).strip()
    if _txt:
        _MAPA.append({'poziom': int(_m.group(1)), 'kotwica': _m.group(2), 'tytul': _txt})
(ROOT / 'docmap.json').write_text(
    json.dumps({'wersja': DOCVER, 'data': DOCDATE, 'tytul': DOCTYTUL, 'naglowki': _MAPA},
               ensure_ascii=False, indent=1), encoding='utf-8')

# ── raport z budowy ───────────────────────────────────────────────────────
n_states = sum(len(d['states']) for d in UHINTS.values())
print(f'✓ {OUT.name}  ({len(HTML) / 1024:.0f} KB)')
print(f'  części / rozdziałów  : {sum(1 for w in NAV if w[0] == "part")} / '
      f'{sum(1 for w in NAV if w[0] == "ch")}')
print(f'  faz IDCC(b)–(e)      : {len(FAZY_BCD)}  (czynności: '
      f'{sum(len(f["czynnosci"]) for f in FAZY_BCD)}, fallbacków: {sum(len(f["fallbacki"]) for f in FAZY_BCD)})')
print(f'  faz IDCC(a)          : {len(FAZY_A)}  (czynności: '
      f'{sum(len(f["czynnosci"]) for f in FAZY_A)}, fallbacków: {sum(len(f["fallbacki"]) for f in FAZY_A)})')
print(f'  czynności ręcznych   : {len(CCM_ACTIONS)}')
print(f'  wierszy pulpitu      : {sum(len(i) for _, i in PULPIT)} (uniwersalny) + '
      f'{sum(len(i) for _, i in PULPIT_A)} (IDCC(a))')
print(f'  kart stanów          : {len(UHINTS)}  / {n_states} stanów')
print(f'  ekranów wpiętych     : {len(USED_SHOTS)}')
print(f'  poprawek stylu       : {_styl_n}')
if STYL_PUDLA:
    print(f'  ⚠ wzorce STYL bez trafienia ({len(STYL_PUDLA)}):')
    for _w in STYL_PUDLA:
        print(f'      {_w[:90]}')
print(f'  odsyłaczy do rejestru: {_kw_n}')
_fb_all = [c for _f in FAZY_A + FAZY_BCD for c in _f.get('fallbacki', [])]
_fb_brak = [c['id'] for c in _fb_all if not (c.get('termin') and c.get('kryterium') and c.get('kto'))]
print(f'  fallbacki rozliczalne: {len(_fb_all) - len(_fb_brak)} / {len(_fb_all)}')
if _fb_brak:
    print(f'  ⚠ fallbacki bez terminu/kryterium/wykonawcy: {_fb_brak}')
    sys.exit(1)
_akt_brak = [c['id'] for _f in FAZY_A + FAZY_BCD for c in _f['czynnosci'] if not c.get('stan')]
if _akt_brak:
    print(f'  ⚠ czynności bez stanu docelowego: {_akt_brak}')
    sys.exit(1)
_znaki = HTML.count('❓')
if _znaki:
    print(f'  ⚠ nierozstrzygnięte znaki zapytania w treści: {_znaki}')
    sys.exit(1)

missing = [f for f in USED_SHOTS if not (ROOT / f).exists()]
if missing:
    print(f'  ⚠ brakujące pliki obrazów: {missing}')
    sys.exit(1)

# ── walidacja kotwic wewnętrznych ─────────────────────────────────────────
_colbad = check_pulpit_cols()
if _colbad:
    print(f'  ⚠ wiersze pulpitu niezgodne z profilem ({len(_colbad)}): {_colbad}')
    sys.exit(1)

# stan bez kategorii oznacza, że drzewko nie zna tej kombinacji kafelków: albo staticHints
# dodał stan, albo któreś źródło się rozjechało. Dokument nie może pokazać stanu bez triage.
if KAT_MISS:
    print(f'  ⚠ stany bez kategorii A–D ({len(set(KAT_MISS))}): {sorted(set(KAT_MISS))[:5]}')
    sys.exit(1)

_wszystkie_id = re.findall(r'\sid="([^"]+)"', HTML)
_ids = set(_wszystkie_id) | {'top'}
_links = re.findall(r'href="#([^"]+)"', HTML)
_dead = sorted({a for a in _links if a not in _ids})
# kotwice procedur źródłowych powstają z tytułów, więc pilnujemy kolizji: przy powtórzonym
# id przeglądarka skacze do pierwszego wystąpienia i skorowidz prowadzi w złe miejsce
_zdublowane = sorted({i for i in _wszystkie_id if _wszystkie_id.count(i) > 1})
if _zdublowane:
    print(f'  ⚠ zdublowane kotwice ({len(_zdublowane)}): {_zdublowane[:5]}')
    sys.exit(1)
_unused = sorted({m['file'] for m in MAN if is_good(m) and m['file'] not in USED_SHOTS})
print(f'  kotwic / linków wewn.: {len(_ids)} / {len(_links)}')
print(f'  ekrany dobre niewpięte: {len(_unused)}')
if _dead:
    print(f'  ⚠ martwe kotwice ({len(_dead)}): {_dead}')
    sys.exit(1)

# surowe wyróżnienia markdownu w treści: czytelnik widzi gwiazdki zamiast pogrubienia
_md = re.findall(r'\*\*[^*\n]{2,60}\*\*', re.sub(r'<[^>]+>', ' ', re.sub(r'<!--.*?-->', '', HTML, flags=re.S)))
if _md:
    print(f'  ⚠ nieprzetworzony markdown w treści ({len(_md)}): {_md[:3]}')
    sys.exit(1)

# zagnieżdżony <a> urywa link w przeglądarce: reszta podpisu przestaje być klikalna
_nested = re.findall(r'<a[^>]*>[^<]*<a', HTML)
if _nested:
    print(f'  ⚠ zagnieżdżone hiperłącza ({len(_nested)}): {_nested[:3]}')
    sys.exit(1)

# ── styl inżynierski: zero form bezosobowych i przypuszczających ──────────
# Każdy import z dokumentu zewnętrznego wnosi je z powrotem, więc pilnuje tego build.
_tekst = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>', '', HTML, flags=re.S)))
_bezosob = {w: len(re.findall(r'\b' + w, _tekst, re.I))
            for w in ('należy', 'trzeba', 'można', 'powin')}
_bezosob = {w: n for w, n in _bezosob.items() if n}
print(f'  kotwice ryzyk NOR/BUP: {_nor_a}+{_bup_a} (odwołań: {_nor_l}+{_bup_l})')
print(f'  form bezosobowych    : {sum(_bezosob.values())}')

# powtórzony id psuje skoki: przeglądarka trafia zawsze w pierwsze wystąpienie
_dup = [i for i, n in Counter(re.findall(r'id="([^"]+)"', HTML)).items() if n > 1]
if _dup:
    print(f'  ⚠ powtórzone kotwice ({len(_dup)}): {_dup[:5]}')
    sys.exit(1)
if _bezosob:
    print(f'  ⚠ formy bezosobowe w dokumencie: {_bezosob}')
    sys.exit(1)

# figura bez klasy „shot" nie ma ramki z przewijaniem, więc szeroki zrzut rozpycha stronę
_gole = [f for f in re.findall(r'<figure([^>]*)>', HTML) if 'shot' not in f]
if _gole:
    print(f'  ⚠ figury bez klasy shot ({len(_gole)}): {_gole[:3]}')
    sys.exit(1)

# ── STICKERY_IDCC.md (ten sam wsad co sekcja 14.2) ────────────────────────
_lines = ['# STICKERY IDCC — szybkie kroki działania', '',
          f'Każdy krok linkuje do pełnej procedury `{OUT.name}` ({DOCVER}, {DOCDATE}).', '']
for _title, _steps in STICKER_STEPS:
    _lines += [f'## {_title}', '']
    _lines += [f'1. [{_t}]({OUT.name}{_h})' for _t, _h in _steps]
    _lines.append('')
(ROOT / 'STICKERY_IDCC.md').write_text('\n'.join(_lines), encoding='utf-8')
print(f'✓ STICKERY_IDCC.md  ({len(STICKER_STEPS)} grup, '
      f'{sum(len(s) for _, s in STICKER_STEPS)} kroków)')
