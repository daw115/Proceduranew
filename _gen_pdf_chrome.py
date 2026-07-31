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
import functools, http.server, os, re, shutil, socketserver, subprocess, sys, threading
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

print(f'✓ {out.relative_to(ROOT)}  ({out.stat().st_size / 1024 / 1024:.1f} MB)')
