#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Druk dokumentu HTML do PDF przez headless Chrome (zachowuje układ, tabele i ekrany).

    python3 _gen_pdf_chrome.py [PROCEDURA_IDCC_TSO_v8]

Dlaczego Chrome, a nie `_gen_pdf.py` (fpdf2): parser fpdf2 nie radzi sobie ze znacznikami v8
(tabele czynności, karty <details>) — gubi tekst i wypisuje surowe tagi. Chrome renderuje
dokument tak samo jak przeglądarka dyspozytora i stosuje reguły @media print z generatora.

Przed drukiem wszystkie <details> są otwierane (katalog stanów, galerie ekranów), aby ich
zawartość trafiła na papier; wersja ekranowa pozostaje nietknięta.
"""
import functools, http.server, json, os, re, shutil, socketserver, subprocess, sys, threading
from pathlib import Path

ROOT = Path(__file__).parent
PORT = 8791

# Kolejność szukania przeglądarki: zmienna CHROME_BIN, Chrome na macOS, Chromium na Linuksie.
CHROME_CANDIDATES = [
    os.environ.get('CHROME_BIN'),
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/opt/pw-browsers/chromium',
    shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chromium-browser'),
]

name = sys.argv[1] if len(sys.argv) > 1 else 'PROCEDURA_IDCC_TSO_v8'
src = ROOT / f'{name}.html'
if not src.exists():
    raise SystemExit(f'Brak pliku: {src}')
CHROME = next((Path(c) for c in CHROME_CANDIDATES if c and Path(c).exists()), None)
if CHROME is None:
    raise SystemExit('Brak Chrome/Chromium. Wskaż binarkę zmienną CHROME_BIN.')

out_dir = ROOT / 'output'
out_dir.mkdir(exist_ok=True)
out = out_dir / f'{name}.pdf'

tmp = ROOT / f'_print_{name}.html'
html = src.read_text(encoding='utf-8')
html = re.sub(r'<details(?![^>]*\bopen\b)', '<details open', html)
tmp.write_text(html, encoding='utf-8')

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


handler = functools.partial(Quiet, directory=str(ROOT))
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(('127.0.0.1', PORT), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

cmd = [str(CHROME), '--headless', '--disable-gpu', '--no-pdf-header-footer',
       '--virtual-time-budget=120000', f'--print-to-pdf={out}']
if sys.platform.startswith('linux') and os.geteuid() == 0:
    cmd.append('--no-sandbox')       # Chromium na Linuksie odmawia startu z konta root
cmd.append(f'http://127.0.0.1:{PORT}/{tmp.name}')

try:
    subprocess.run(cmd, check=True, capture_output=True)
finally:
    srv.shutdown()
    tmp.unlink(missing_ok=True)

# ══════════════════════════════════════════════════════════════════════════
# Dokument nadzorowany: spis treści ze stronami, żywa pagina, zakładki
# ══════════════════════════════════════════════════════════════════════════
mapa_plik = ROOT / 'docmap.json'
if not mapa_plik.exists():
    print(f'✓ {out.relative_to(ROOT)}  ({out.stat().st_size / 1024 / 1024:.1f} MB)')
    print('  (brak docmap.json — pominięto spis treści, paginę i zakładki)')
    raise SystemExit

import fitz                                    # PyMuPDF: tylko krok drukujący

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
MARG_X, GORA, DOL = 32, 46, 30                 # marginesy stron spisu treści (pkt)

FONT_OBJ = fitz.Font(fontfile=FONT)
FONT_OBJ_B = fitz.Font(fontfile=FONT_B)


def szerokosc(tekst, rozm, gruby=False):
    """Szerokość tekstu w użytym kroju; metryki helv dawałyby przesunięte kropki."""
    return (FONT_OBJ_B if gruby else FONT_OBJ).text_length(tekst, fontsize=rozm)


mapa = json.loads(mapa_plik.read_text(encoding='utf-8'))
naglowki = mapa['naglowki']
doc = fitz.open(out)
W, H = doc[0].rect.width, doc[0].rect.height


def strona_naglowka(tytul, od):
    """Numer strony, na której zaczyna się nagłówek; szukamy w kolejności dokumentu."""
    frag = tytul[:60]
    for i in range(od, len(doc)):
        if doc[i].search_for(frag, quads=False):
            return i
    for i in range(od, len(doc)):               # skrócone dopasowanie dla łamanych tytułów
        if doc[i].search_for(frag[:28], quads=False):
            return i
    return None


kursor, brak = 0, []
for h in naglowki:
    nr = strona_naglowka(h['tytul'], kursor)
    if nr is None:
        brak.append(h['tytul'])
        h['strona'] = kursor
    else:
        h['strona'] = nr
        kursor = nr
if brak:
    print(f'  ⚠ nie znaleziono w PDF nagłówków ({len(brak)}): {brak[:5]}')
    raise SystemExit(1)

# ── strony spisu treści ───────────────────────────────────────────────────
WIERSZ = 15.2
mieszcza = int((H - GORA - DOL) / WIERSZ)
ile_stron = max(1, -(-(len(naglowki) + 3) // mieszcza))    # +3 na tytuł sekcji

toc = fitz.open()
poz, idx = 0, 0
while idx < len(naglowki):
    strona = toc.new_page(width=W, height=H)
    y = GORA
    if poz == 0:
        strona.insert_text((MARG_X, y), 'Spis treści', fontname='dejaB', fontfile=FONT_B, fontsize=15)
        y += 26
    while idx < len(naglowki) and y < H - DOL:
        h = naglowki[idx]
        gruby = h['poziom'] == 2
        wciecie = MARG_X + (0 if gruby else 16)
        nr_str = str(h['strona'] + 1 + ile_stron)
        tytul = h['tytul'] if len(h['tytul']) <= 88 else h['tytul'][:87] + '…'
        font, plik_f, rozm = ('dejaB', FONT_B, 9.6) if gruby else ('deja', FONT, 9.1)
        strona.insert_text((wciecie, y), tytul, fontname=font, fontfile=plik_f, fontsize=rozm)
        szer_nr = szerokosc(nr_str, rozm, gruby)
        strona.insert_text((W - MARG_X - szer_nr, y), nr_str, fontname=font, fontfile=plik_f,
                           fontsize=rozm)
        szer_t = szerokosc(tytul, rozm, gruby)
        x0, x1 = wciecie + szer_t + 6, W - MARG_X - szer_nr - 6
        if x1 - x0 > 12:                                   # kropki prowadzące
            krok = szerokosc('. ', rozm)
            strona.insert_text((x0, y), '. ' * int((x1 - x0) / krok), fontname='deja',
                               fontfile=FONT, fontsize=rozm, color=(.62, .65, .69))
        y += WIERSZ + (2.4 if gruby else 0)
        idx += 1
    poz += 1

doc.insert_pdf(toc, start_at=0)
toc.close()

# ── żywa pagina ───────────────────────────────────────────────────────────
rozdzial, biezacy = {}, ''
for h in naglowki:
    if h['poziom'] == 2:
        rozdzial[h['strona'] + ile_stron] = h['tytul']
etykieta = f"Procedura IDCC (TSO / PSE) · {mapa['wersja']}"
for i, strona in enumerate(doc):
    biezacy = rozdzial.get(i, biezacy)
    y = H - 18
    strona.draw_line(fitz.Point(MARG_X, y - 9), fitz.Point(W - MARG_X, y - 9),
                     color=(.78, .80, .83), width=.5)
    strona.insert_text((MARG_X, y), etykieta, fontname='deja', fontfile=FONT, fontsize=7.4,
                       color=(.42, .45, .5))
    nr = f'Strona {i + 1} z {len(doc)}'
    szer_nr = szerokosc(nr, 7.4)
    # tytuł rozdziału mieści się tylko wtedy, gdy nie wchodzi na etykietę ani na numer strony
    wolne = (W - MARG_X - szer_nr) - (MARG_X + szerokosc(etykieta, 7.4)) - 24
    if i >= ile_stron and biezacy and wolne > 60:
        srodek = biezacy
        while szerokosc(srodek, 7.4) > wolne and len(srodek) > 12:
            srodek = srodek[:-2]
        if srodek != biezacy:
            srodek = srodek.rstrip(' ,.:') + '…'
        strona.insert_text(((W - szerokosc(srodek, 7.4)) / 2, y), srodek, fontname='deja',
                           fontfile=FONT, fontsize=7.4, color=(.42, .45, .5))
    strona.insert_text((W - MARG_X - szer_nr, y), nr, fontname='deja', fontfile=FONT, fontsize=7.4,
                       color=(.42, .45, .5))

# ── zakładki i metadane ───────────────────────────────────────────────────
doc.set_toc([[h['poziom'] - 1, h['tytul'], h['strona'] + 1 + ile_stron] for h in naglowki])
doc.set_metadata({'title': f"{mapa['tytul']} {mapa['wersja']}", 'author': 'PSE',
                  'subject': 'Procedura operacyjna procesu IDCC (Intraday Capacity Calculation)',
                  'keywords': 'IDCC, CCM, Core CC Tool, Perun4V, TSO, PSE, procedura dyżurowa'})

tmp_out = out.with_suffix('.tmp.pdf')
doc.save(tmp_out, garbage=3, deflate=True)
doc.close()
tmp_out.replace(out)

print(f'✓ {out.relative_to(ROOT)}  ({out.stat().st_size / 1024 / 1024:.1f} MB)')
print(f'  spis treści: {ile_stron} str. / {len(naglowki)} pozycji · zakładki: {len(naglowki)}')
