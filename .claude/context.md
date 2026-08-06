# Kontekst projektu Procedura IDCC

Aktualizacja: 2026-06-25

## Cel
Procedura operacyjna obsługi punktu IDCC dla TSO (PSE) + monitorowanie CCM
(Capacity Calculation Module). Dwa nurty: (1) dokument procedury HTML/DOCX/PDF,
(2) dane dla pulpitu CCM (mapowanie kafelków na statusy programu).

## Najnowsza praca (24.06)
- `_build_statichints.py` — generator słownika `staticHints` (TypeScript) dla
  WSZYSTKICH plików IDCC. Źródła:
  - `Stany_kafelkow_per_plik_IDCC.xlsx` (stany per kod: marker+fill = kafelek,
    pełne ramki: sytuacja, procedury awaryjne, opis pliku, ścieżka)
  - `CCM/staticHints-przyklad-dla-FID1-831.txt` (wzór formatu + enumy AC do walidacji)
- Wynik: `CCM/staticHints-IDCC-all.txt` (9590 linii)
  - **71 kluczy** w formacie `'NAZWA^KOD'` (np. `AC^FID1-831`, `IVA^FID2-710`,
    `Final Intraday NTC^FID3-921`)
  - **974 stany** (bloki `status:` → DashboardItemStatus)
  - **0** oznaczeń `/*?*/` — mapowanie pełne wg oficjalnej legendy enumów
- Mapowanie kafelek(marker,fill) → DashboardItemStatus: 13 kombinacji 1:1
  (UNKNOWN, FAILURE, SUCCESS, FORCEDSUCCESS, SENTMANUALLY, SENTMANUALLYAFTERCET,
  ACKNOTRECEIVED, WARNING, EXCEEDED, FILESIZEBAD, PROCESSRUNNING, CONN_AFTER_CET)
- Walidacja: skrypt sprawdza dokładność per-enum na wzorze AC 831 (ma być 100%);
  dedup identycznych stanów (IDCC(b)+IDA3 po usunięciu godzin)
- Arkusze źródłowe (7): AC 831 (2CCT), GLSK CBCORA 607-617 (2CCT),
  ATC 928 (zwrotny), IVA 710 (3COL), Paczki PERUN (2MS), Skladowe MinIO (MIN),
  sFTP-ZP NTC MD250 IGM (SFTP)

## Wcześniej (22.06 i starsze)
- `PROCEDURA_IDCC_TSO_v5_2.html` / `.pdf` / `_EDYTOR.html` / `.docx` — pełna
  procedura z monitorowaniem CCM (kafelki, 82 stany, pulpit, instrukcja dyspozytora)
- `CCM/info.pdf` (6.4 MB) + `_build_info_pdf.py`
- `CCM/mail_opis_prac.html` + `_build_mail.py` — mail z opisem prac
- `CCM/edytowalny-info.docx`
- Komplet popupów `Przyklady_FID*` (FID1/2/3/3C × 607/617/831/928)
- `img_ccm/tiles/` — ikony kafelków (13 png: kolory + markery R/W/q/!/excl)

## Nowy dokument v6 (25.06)
- `_build_procedura_v6.py` → `PROCEDURA_IDCC_TSO_v6.html` (~894 KB) — szczegółowa instrukcja
  z ekranami + karty-stickery (skrót z hiperłączem do detalu).
- Dwuwarstwowa: tablica 13 kart-stickerów (cover) + mini-stickery per sekcja → detal.
- 13 sekcji: proces, narzędzia N01–N22, legenda statusów (kafelki img_ccm/tiles),
  katalog 126 plików FIDx (z 974 stanami z staticHints), czynności CCM (C.1–C.5),
  walidacja NOR, walidacja BUP, GLSK 607 (32 stany), Kreator IDCF, AC w ZP,
  procedury P01–P06, ryzyka U01–U23, buckety MinIO + mapa relacji.
- **301 screenów wpiętych** z manifestu (audyt 309 ekranów: 234 clear, 67 cropped,
  6 dup, 2 blurred). Manifest: `screens_manifest.json` (+ części `screens_manifest_*.json`).
- Sekcje referencyjne (narzędzia/ryzyka/procedury/buckety) generowane z `Inwentarz_IDCC.md`
  (markdown→HTML, wycinki bez duplikacji).
- Zweryfikowane w przeglądarce (preview): 126 kart, 126 tabel stanów, 13 sekcji,
  0 brakujących obrazów, 0 błędów konsoli.
- DO ZROBIENIA: eksport DOCX/PDF (master = HTML); PDF wymaga paginacji (strona ~64000 px).

## v6 — rozszerzenia (26.06)
- Narzędzia BEZ numeracji Nxx: nagłówki = unikalna nazwa, kotwice #Nxx wewnętrznie; ścieżki katalogu +
  źródła = hiperłącza do definicji (304 linki). Transform: `denumber()` / `linkify_refs()` / CODE2NAME.
- Tabele stanów: kolumna „Status kafelka" = graficzne KAFELKI (img_ccm/tiles), nie opis słowny
  (2492 kafelki; ENUM2TILE, status_tile(); opis statusu w tooltipie).
- Podpisy screenów BUP naprawione (38 bez diakrytyków → poprawione); wykluczone nieczytelne/duplikaty (299 screenów).
- OPIS PROCESU (BPD) w sekcji 1 — wersja PSE-FOCUSED (finalna, zastąpiła pełne tłumaczenie):
  tylko kroki istotne dla PSE, nazwy pod-procesów PO ANGIELSKU, IDCC(a) osobno,
  IDCC(b)–(d) JAKO JEDEN opis z tabelą różnic (FID2/FID3C/FID3), kody FIDx, bardzo treściwie.
  Fragmenty: `process2_glos.html` (skróty EN, zakres PSE, 8 plików wejściowych),
  `process2_a.html` (7 kroków, 9 fallbacków PSE), `process2_bcd.html` (11 kroków, 18 FIDx),
  `process2_mail.html` (19 szablonów maili Core ID 01–20 bez 15, treść EN, „Kiedy" PL,
  znacznik „⚑ dotyczy granic PSE" → .psemark). Źródła: Core_IDCC_BPD.txt + Email_Templates_IDCC.txt
  (kopia z /Volumes/SSD/Downloads/proceduraaaaa/Email_Templates_for_Go_live_Core_IDCC.docx — to TXT).
  Pod-nawigacja: #proc-pse/#proc-a/#proc-bcd/#proc-mail. Stare `process_*.html` (pełne tłumaczenie,
  203 KB) zostają na dysku, ale NIE wchodzą do dokumentu.
- STICKERY: tablica 14 kart (dodany 📧 Szablony maili → #proc-mail). Generator tworzy też
  `STICKERY_IDCC.md` — wkład do stickerów (karty skrócone + hiperłącza do kotwic v6, z jednego
  źródła STICKERS + mini-stickery sekcji).
- staticHints zaktualizowany zewnętrznie 26.06 05:53 → 986 stanów (było 974); dokument odzwierciedla.

## v6 — kontrola jakości i przebudowa (14.07)
- Przegląd tekstowy fragmentów procesowych: poprawione niezgrabne strony bierne i kalki
  („PSE jest przypomniane" → „PSE otrzymuje mailowe przypomnienie", „PSE dotknięte" →
  „PSE monitoruje wynik na swoich granicach", „PSE informowane (TSO); UMM" → pełne zdania,
  „plik brakuje" → „brakuje pliku"); „DISCLAIMER" → „Uwaga"; „Pliki wejściowe PSE" →
  „Kluczowe pliki PSE" (tabela zawiera też pliki zwrotne). 0 słów bez diakrytyków.
- Kontrola screenów (PIL): 309/309 plików istnieje, 0 uszkodzonych. 52 mikro-wycinki ikon
  (<140×140 px) przeniesione z galerii do zwartych pasków „Elementy interfejsu" w rozmiarze
  rzeczywistym (is_micro(), .iconstrip) — nie są już rozciągane na szerokość kolumny.
- Wynik przebudowy: 253 figury + 46 ikon w paskach; 19 kart maili; 2492 kafelki stanów
  (126 wpisów katalogu → 71 unikalnych kodów → 1552 stany; 9 nowych kodów z staticHints
  nie występuje w katalogu popup_content, stąd bez zmiany liczby kafelków).
- STICKERY_IDCC.md przegenerowany (14 kart).

## v7 — KOMPLETNA procedura (14.07 wieczór)
- `_build_procedura_v7.py` → `PROCEDURA_IDCC_TSO_v7.html` (1,16 MB, 18 sekcji) — "wszystko
  istotne z perspektywy TSO, skondensowane": BPD (process2_*), harmonogram HLBP CCCt 4.2
  (frag7_harmonogram, tabela zbiorcza wg Skróconej v4.1 + 51 wierszy faz z xlsx + korekty
  v4_1_official), przebieg nominalny + ERR-I/Process failed/B1–B4 (frag7_happyday z QuickRef
  i Skróconej), maski IVA/numery MV/timestampy Perun/ścieżki MinIO (frag7_maski), walidacja
  NOR v0.21 + BUP v0.32 z F109→F308 (frag7_walidacja), slice'y v5_2 (v52_slice/v52_h3block:
  §4A–4D=#s4a–d, §5+§6 w details, 7M.1/3/7–14 z idkami ccm-*, §8=#s8, aneks=#aneks),
  pełna baza ryzyk R01–R29 (Ryzyka_pelna_baza md→HTML) + U-kody/ACK w details, kontakty
  operacyjne (CCC/USY/kdm6 z telefonami), katalog 78 plików/965 stanów, 19 maili, 253 figury.
- STICKERY: sekcja 18 NA KOŃCU dokumentu — 9 grup scenariuszy, 41 krótkich kroków w punktach,
  KAŻDY krok = hiperłącze do kotwicy w procedurze; walidacja kotwic asercją w buildzie.
  Cover board usunięty. STICKERY_IDCC.md przegenerowany w tym samym formacie.
- Poprawki w buildzie: gołe kody Nxx ze slice'ów → linki z nazwą narzędzia (denumber rozszerzony),
  balans divów slice'ów (_div_balance), normalizacja Happy Day.
- `_gen_pdf.py` sparametryzowany (argv) → output/PROCEDURA_IDCC_TSO_v7.pdf (158 KB).
- v6 nietknięta. Agenci treściowi padli na limicie sesji — fragmenty zbudowane inline
  (slice v5_2 zamiast przepisywania; autorskie tylko harmonogram/maski/happyday/walidacja).

## v7 — warstwa komentarzy recenzenta (14.07 noc)
- `_comments_widget.html` wpinany przez generator przed </body> (poza f-stringiem).
  Offline: tryb komentowania (klik w blok, opcjonalny cytat z zaznaczenia), pinezki numerowane,
  panel z listą (skok do celu + flash), edycja/usuwanie, localStorage (klucz idcc_v7_comments),
  eksport/import JSON + eksport Markdown (do przekazania zmian), ukryty w druku.
- Naprawa v52_slice: fallback końca dokumentu (v5_2 nie ma </main>, ma podwójny </body></html>) —
  aneks nie wciąga już ogona; defensywne czyszczenie </body>/</html> ze slice'ów.
- Test funkcjonalny headless Chrome: render() OK, seed 2 komentarzy → panel + pinezki OK.

## v8 — przebudowa wokół uniwersalnego pulpitu (31.07)
- `_build_procedura_v8.py` → `PROCEDURA_IDCC_TSO_v8.html` (~610 KB, 14 rozdziałów). Założenie
  główne: JEDEN uniwersalny pulpit FIDx dla IDCC(b)–(e) (iteracja = podstawienie prefiksu
  FID2/FID3C/FID3), IDCC(a) osobno; opisane WSZYSTKIE czynności: automatyczne (A),
  dyspozytorskie (D) i fallbackowe (F) — 8 faz b–e (48 czynności, 31 fallbacków) + 6 faz a
  (15 czynności, 11 fallbacków); 13 czynności ręcznych CCM z ekranami.
- Katalog stanów uniwersalny: 24 karty kodów / 313 stanów (zamiast 78 plików per iteracja w v7).
- Domknięcie treści w tej sesji:
  - rozdz. 9.1 „Ryzyka uniwersalne U01–U23" (wycinek Inwentarza) — naprawia 246 wiszących
    linków `#Uxx`; U→R linkowane tylko dla kodów istniejących w bazie ryzyk (R08/R10 nie istnieją).
  - rozdz. 11 „Kwestie otwarte" (TODO-3…8 z Inwentarza) — cel linku `#todo` z opisu bucketu `mam/`.
  - ekrany: 111 → 291 wpiętych (galerie zwijane: Kreator IDCF, 32 stany GLSK FID607, NOR_03,
    BUP_03; dymki błędów i przykładowe wiersze pulpitu przy legendzie). Niewpięte 8 = mikroikony.
- Naprawy błędów budowy:
  - wycinek tabeli ACK ciął się na `|---|` (separator markdown) → tabela kończyła się na nagłówku;
    ogranicznik zmieniony na `<a id="procedures">`.
  - nagłówki z wycinków Inwentarza wchodziły jako `<h1>/<h2>` ze starą numeracją („1.A.", „3.G.")
    i konkurowały z rozdziałami v8 → `reheading()`: h1 out, h2→h3 bez numeru, h3→h4.
  - tabele z markdownu (21 szt.) były bez stylu → CSS `main table:not([class])` jak `.ref`.
  - `~~przekreślenie~~` (brak w python-markdown) → `<del>`; „HTML §9" → „Procedura v5.2 §9".
- Build waliduje teraz kotwice wewnętrzne (672 linki / 209 kotwic, 0 martwych) i pliki obrazów —
  martwa kotwica = exit 1.
- `_gen_pdf_chrome.py` (nowy) — druk przez headless Chrome z rozwinięciem `<details>`;
  `_gen_pdf.py` (fpdf2) NIE nadaje się do v8 (gubi tekst, wypisuje surowe tagi).
  CSS druku: pulpit skalowany do szerokości strony, `::details-content` widoczne, tytuły kart zachowane.
- Weryfikacja w przeglądarce: 14 h2 (dokładnie rozdziały), 1 h1, 0 martwych kotwic, 0 błędów konsoli,
  0 obrazów 404, brak przewijania poziomego przy 1280 px.

## v8 — przegląd językowy i styl inżynierski (31.07, druga tura)
- **Zero długich myślników** w dokumencie (było 1379). `nodash()` w generatorze działa na gotowym
  HTML (tekst + atrybuty title/alt), więc obejmuje WSZYSTKIE źródła: staticHints, Inwentarz,
  karty ryzyk, fragmenty frag7_*/process2_*. Reguły: „—" jako jedyna treść komórki → „brak";
  „krótka etykieta — opis" → dwukropek; pozostałe wtrącenia → przecinek; myślnik otwierający
  węzeł po znaczniku zamykającym → przecinek (kontynuacja zdania), po znaczniku otwierającym → usuwany.
  Każda linia węzła przetwarzana osobno (listy). Myślniki w źródłach zostają, bo są delimiterem
  dla `split('—')` przy budowie nawigacji; normalizacja następuje na wyjściu.
  UWAGA na regex: dopasowanie musi używać lookahead `(?=<)`, inaczej skonsumowany znak `<`
  psuje rozpoznanie kolejnego znacznika i zdania sklejają się bez separatora
  (objaw: „Wiersz <strong>AC (FIDx-831)</strong>oba kafelki zielone").
- Teksty autorskie przepisane na styl inżynierski: krótkie zdania oznajmujące, tryb rozkazujący,
  wyliczenia jako listy (`<li>` każdy w nowej linii źródła). Przepisane: lead rozdziałów 1–14,
  zasada dokumentu, rola dyspozytora, wartości operacyjne v4.1, jak czytać tabelę, D0.2, D7.1, D7.2.
- Ujednolicony tryb rozkazujący także w tekstach importowanych (`IMPERATIV` w `univ_text`):
  „należy zweryfikować" → „zweryfikuj", „Zweryfikować" → „Zweryfikuj" itd. Pozostały tylko
  poprawne formy typu „TSO mają zweryfikować".
- **Powielanie ekranów przy odwołaniach** (`refshot()` + `auto_refshot()`): czynność lub fallback
  powołujący się na operację w CCM dostaje kluczowy ekran tej operacji na miejscu, bez skoku do
  rozdz. 3. Wyzwalacze: jawny `ref='#cX'` oraz wzorce tekstowe (`TEXT2ACTION`: IVA BACKUP → C.12,
  status ręczny → C.11, Manual Upload → C.9, Informacje → C.6 itd.). 18 powiązań przy czynnościach
  + 4 ekrany operacji na wstępie katalogu stanów (rozdz. 7); 22 bloki, 305 figur.
  Wzorce zawężone po przeglądzie trafień: „Manual Upload" w liście dostępów i „IVA BACKUP"
  w adresacie zgłoszenia nie wyzwalają już ekranu (fałszywe trafienia D0.2 i D7.2).
- Naprawiona usterka źródłowa staticHints: brak separatora w „Core CC Tool szczegóły w bazie ryzyk".
- Dokument: 625 KB, 0 martwych kotwic (703 linki wewnętrzne), 727 pozycji list, 0 błędów konsoli.

## v8 — podział na dwie grupy procedur (31.07, trzecia tura)
- **Kolejność zmieniona: IDCC(a) przed IDCC(b)–(e).** Rozdz. 4 = „Grupa I: IDCC(a), iteracja dzienna"
  (własny pulpit, jeden zestaw godzin), rozdz. 5 = „Grupa II: IDCC(b)–(e), iteracje śróddzienne"
  (jeden wzorzec, procedury identyczne). Rozdz. 1.2 opisuje podział na grupy tabelą z rowspan.
- **Godziny per przypadek**: `faza_times()` otwiera każdą fazę tabelą „Bramki czasowe w tej fazie
  (TET / CET)" wygenerowaną z PULPIT/PULPIT_A + TIMES. Dla grupy II kolumny to IDCC(b) FID2 /
  IDCC(c) FID3C / IDCC(d)+(e) FID3, dla grupy I jedna kolumna IDCC(a). 10 tabel.
  Dopasowanie obszaru ignoruje dopisek w nawiasie, a faza „składowe agregatu" pokazuje pozycje
  poziomu 1 zamiast nagłówków.
- **Dwa błędy w danych czasowych naprawione** (dotyczyły też macierzy z rozdz. 2.3):
  1. `TIMES` było kluczowane surową nazwą przepływu zawierającą numer iteracji („Raporty ID3C
     z Perun"), więc każda iteracja tworzyła osobny wpis i godziny (c)/(d) znikały → klucz
     przepuszczony przez `univ_text()`.
  2. `times_row()` zwracało trafienie po nazwie zamiast scalenia; przy niespójnych nazwach
     („Final Intraday NTC" vs „NTCs") gubiło IDCC(c) → teraz `{**merged, **exact}`.
  Kontrola: 0 braków w tabelach faz; jedyny pozostały brak to DACF_IGM_UCT (tylko IDCC(b)).
- **Ekrany dopasowane do przypadku**: pulpit IDCC(a) (ccm-004/056/051/026) vs pulpit śróddzienny
  (ccm-015/098/059); fazy A2/A4/A5 dostały ekrany FID1, fazy F1/F3/F4/F5 ekrany FID2 i FID3C
  z podpisami wskazującymi iterację (`podpisy=` w definicji fazy → `cap_over` w `shots()`).
  321 figur.

## v8 — kontakty, stickery, spójność linków (31.07, czwarta tura)
- **Kontakty operacyjne wróciły do dokumentu** (v7 je miała, v8 zgubiła). Rozdz. 10, kotwica
  `#kontakty`: 7 pozycji (TSCNET, Coreso, USY IDCC, USY ECP/EDX, kdm6, CIZ/WPO, PSE Innowacje)
  z telefonami. Dokument w 32 miejscach każe „zadzwonić do CCC", a numeru nie było nigdzie.
  Te wystąpienia są teraz linkami do tabeli (`on_plain_text` + regex po zbudowaniu HTML).
- **Stickery przeniesione z v7 na v8**: rozdz. 14.2, 9 grup / 46 kroków, każdy krok = hiperłącze
  do kotwicy v8 (mapowanie kotwic v7→v8: `#ccm-c1`→`#c1`, `#hd-b2`→`#B2`, `#sec-katalog`→`#stany`
  itd.). `STICKERY_IDCC.md` generowany z tego samego wsadu (wcześniej wskazywał na v7).
- **Checklisty (14.1) dostały kotwice** — 26 pozycji, każda ze strzałką do miejsca w procedurze.
- **Klucz localStorage widgetu komentarzy per wersja** (`idcc_v8_comments`). Widget kotwiczy
  komentarze przez hostId + indeks węzła, więc wspólny klucz przenosił komentarze z v7 na
  przypadkowe bloki v8. Generator podmienia klucz z asercją na 1 trafienie.
- **Naprawiony zagnieżdżony `<a>`** (błąd sprzed tej tury): linkowanie kodów Rxx w skorowidzu U
  trafiało w tekst „karty ryzyk R01–R29" już opakowany w link, przez co „(rozdz. 9.2)" przestawało
  być klikalne. Oba linkowania idą teraz przez `on_plain_text()` (pomija znaczniki i wnętrze `<a>`).
  Build waliduje: 0 zagnieżdżeń, inaczej exit 1.
- `_gen_pdf_chrome.py` przenośny: szuka przeglądarki (CHROME_BIN → Chrome macOS → Chromium Linux)
  i dokłada `--no-sandbox` przy uruchomieniu z konta root na Linuksie.
- Stan po turze: HTML 643 KB, 214 kotwic / 809 linków wewnętrznych (0 martwych), 892 obrazy
  (0 nieładujących się), 0 błędów konsoli, PDF 185 stron / 16,1 MB.

## v8 — stan pulpitu per zdarzenie + kontrola kolumn (31.07, piąta tura)
- **Ekrany pulpitów FIDx i FID1 są nietykalne** (decyzja użytkownika). Zestawy `PULPIT_A_SHOTS`
  (rozdz. 4.1) i `PULPIT_BE_SHOTS` (rozdz. 5.1) zostają na swoich miejscach; rozdz. 2 pokazuje
  tylko tabele układu, a nowy punkt 2.1 (IDCC(a)) odsyła po ekrany do rozdz. 4.
- **Wycinki pulpitu per zdarzenie** (`pulpit_event()` + `EVENT_PULPIT`, 9 bloków / 48 kafelków
  w rozdz. 6): dla każdego zdarzenia (przebieg nominalny, IVA BACKUP, ERR-I, Process failed,
  B1–B4, brak ACK) tabela z wierszami pulpitu i kafelkami wstawionymi w odpowiednie kolumny.
  `real_state()` szuka kombinacji w katalogu stanów i **asercja odrzuca kombinacje nieistniejące**,
  więc w dokumencie nie da się pokazać znacznika, który realnie nie występuje; opis sytuacji
  brany jest z tego samego wpisu katalogu. Kod w wierszu linkuje do karty stanów `#st-...`.
- **Trzy wiersze pulpitu miały kafelek w złej kolumnie** (znalezione przy tej asercji):
  `Raporty IDx z Perun` i `Raporty IDx ATC z Perun` (RAP_PERUN_IDx*) miały MinIO zamiast
  sFTP/ZP, `MD250` (FID1-250) miało CCtool wysł. + zwalid. zamiast sFTP/ZP. Potwierdzone w obu
  źródłach (`popup_content_IDCC.json` profil SFTP + kolumny w staticHints). Poprawione też
  w checkliście dyżuru.
- `check_pulpit_cols()` w buildzie porównuje kolumny każdego wiersza z profilem pozycji
  (2CCT / 3COL / 2MS / MIN / SFTP); rozjazd = exit 1. Wyjątek: IVA Backup dzieli kod z IVA,
  więc profil czytany jest z `FIDx-710_BACKUP` (ta sama konwencja co `times_row()`).
- Dokument: 670 KB, 962 obrazy (0 nieładujących się), 215 kotwic / 840 linków, PDF 193 strony.

## v8 — przebudowa układu na części I–VI (31.07, szósta tura)
- Układ prowadzi teraz przez dyżur, a nie przez obiekty. **6 części / 21 rozdziałów**:
  I Wprowadzenie do procesu (1 proces i zakres, 2 BPD),
  II Definicje (3 pulpit, 4 legenda kafelków, 5 bramki TET/CET + harmonogram, 6 identyfikatory/maski),
  III Przebieg normalny (7 przebieg nominalny, 8 czynności ręczne CCM, 9 grupa I, 10 grupa II,
  11 walidacja domeny FBA), IV Ryzyka (12 U/R, 13 kody ACK),
  V Procedury awaryjne (14 skorowidz objaw→procedura, 15 tryby zastępcze i B1–B4, 16 katalog stanów,
  17 procedury P01–P06), VI Materiały dyżurowe (18 narzędzia i kontakty, 19 dane referencyjne,
  20 maile, 21 checklisty i stickery).
- **Decyzje użytkownika**: fallbacki F zostają przy fazach (kontekst iteracji), a część V otwiera
  skorowidz z linkami; numeracja ciągła 1–21 z nagłówkami części jako separatorami.
- `render_skorowidz()` — tabela objaw → faza → procedura z 42 fallbacków (FAZY_A + FAZY_BCD);
  wiersze fallbacków dostały kotwice `id="fb-<ID>"`.
- BPD przeniesione z końca na początek (to jest wprowadzenie), `frag7_walidacja` wydzielone
  z BPD do części III razem z galeriami NOR/BUP, `frag7_happyday` rozcięte na przebieg nominalny
  (część III) i tryby awaryjne (część V) w miejscu `hd-iva-backup`.
- **Numeracja liczona przy budowie**: nagłówek oznaczony `§` dostaje numer z kolejności w dokumencie
  (`_numer()`), a `fix_refs()` przelicza treść linków liczbowych wg mapy `NUMS`. Przestawienie
  rozdziału nie wymaga już poprawiania numerów w tekście ani w nawigacji; NAV też bierze numery
  z `NUMS`. Asercja odrzuca link o treści liczbowej wskazujący na nienumerowany cel (tak wyszło
  odesłanie do mapy relacji, zamienione na link tekstowy).
  UWAGA: podmiana numeru musi używać `\d+(?:\.\d+)?`, nie `[0-9.]+` — inaczej trafia w kropkę
  w „rozdz." i daje „rozdz5 2.4".
- Kotwice bez zmian, więc stickery, checklisty i komentarze recenzenta działają dalej.
- Druk: każda część zaczyna nową stronę, nagłówek części bez wypełnienia tłem.
- Dokument: 684 KB, 265 kotwic / 943 linki (0 martwych), 962 obrazy, PDF 199 stron.

## v8 — przegląd językowy: styl inżynierski, punkty, polecenia (31.07, siódma tura)
- **Zero form bezosobowych i przypuszczających**: „należy", „trzeba", „można", „powinien" = 0
  wystąpień w dokumencie. Osiem fraz z katalogu stanów i Inwentarza zamienionych listą `STYL`
  na wyjściu (źródła bez zmian), reszta poprawiona w tekstach autorskich.
- **Wstępy 14 faz przepisane na punkty** z etykietami (Zakres, Pliki obowiązkowe, Kontrola
  dyspozytora, Bramki, Skutek braku…). `wstep` renderuje się teraz w `<div class="lead">`,
  bo zawiera listy (`<ul>` w `<p>` to niepoprawny HTML).
- **11 wprowadzeń rozdziałów** przepisanych: zdanie wiodące + `ul.kv` z etykietami.
- **Opisy kroków BPD** (`bpd_punkty()`): akapit rozcinany na znanych etykietach
  (Ścieżka, Bramki, Fallbacki, Terminy, Uwaga, Harmonogram, Współodpowiedzialność, Opóźnienia)
  na zdanie wiodące + punkty. Treść merytoryczna nietknięta, bo cięcie idzie tylko po etykietach.
  Dodatkowo „TET gg:mm, CET gg:mm" dostaje etykietę „Bramki".
- **193 surowe myślniki markdownu** wewnątrz pozycji list zamienione na zagnieżdżone `<ul class="sub">`
  (`podlisty()`), stosowane do kart ryzyk, narzędzi, procedur, ACK, U-kodów i TODO.
  python-markdown nie rozpoznaje ich wewnątrz `<li>` i zostawiał blok tekstu z myślnikami.
- **29 kart ryzyk**: nagłówek „Aplikacja … Źródło … U-kod … Wpływ" rozbity na `ul.kv.meta`
  (`karta_meta()`).
- Przecinek przed zdaniem podrzędnym po trybie rozkazującym („sprawdź czy" → „sprawdź, czy"),
  10 miejsc.
- Efekt mierzalny: akapity dłuższe niż 230 znaków 105 → 50 (reszta to opisy kroków BPD, karty
  ryzyk i angielskie szablony maili), pozycji list 700 → 1185.
- Dokument: 690 KB, 265 kotwic / 943 linki (0 martwych), 962 obrazy, PDF 207 stron.

## v8 — ekrany wszędzie tam, gdzie treść ich wymaga (31.07, ósma tura)
- **Powtórzenia ekranów dopuszczone** (decyzja użytkownika). `gallery()` nie filtruje już po
  `USED_SHOTS`, więc galerie NOR/BUP pokazują komplet materiału źródłowego, nawet jeśli ekran
  wystąpił wcześniej przy czynności lub w karcie ryzyka.
- **Karty ryzyk: 0 → 30 figur.** Karty wskazywały ekran słownie („📷 BUP DA Rys. 12"), ale go nie
  pokazywały. `RYS2SHOT` odwzorowuje 22 wzorce odwołań na pliki z manifestu, a `wpnij_rysunki()`
  dokłada pasek „Ekrany do tej procedury" na końcu karty (wstawianie w konkretną pozycję listy
  jest zawodne przy listach zagnieżdżonych). Bez ekranu zostają tylko R07 i R24, bo odsyłają do
  sekcji dokumentu (§5.4, §8.8), a nie do rysunku.
  PUŁAPKA: w źródle separatorem jest długi myślnik („Rys. 11 — Core CC Tool"), dwukropek pojawia
  się dopiero po `nodash()` na końcu budowy. Wzorce muszą kończyć się na `(?!\d)`, nie na `[:,]`.
  DRUGA PUŁAPKA: kartę zamyka akapit z kotwicą następnej karty, więc pasek wstawiamy przed nim,
  inaczej ekrany R01 trafiają do R02.
- **Narzędzia (rozdz. 18): 0 → 8 figur** — N01 CCM, N02 CCCt, N03 Perun4V, N04 MinIO, N06 ZP,
  N08 Kreator IDCF, N11 kdm6.
- Ekrany dołożone też w rozdz. 2 (diagramy architektury), 5 (mapa etapów procesu), 14 (legenda
  jako punkt wyjścia do rozpoznania objawu), 19 (bucket MinIO, publikacja).
- **Mikroikony w legendzie**: pasek `iconstrip` z 7 wycinkami interfejsu w rozmiarze rzeczywistym.
- Bilans: 408 figur z 291 unikalnych plików. Niewpięte 11 z 309 pozycji manifestu i wszystkie są
  duplikatami, ujęciami rozmytymi albo wycinkami bez kontekstu („nieczytelna miniaturka Edit").
- Dokument: 1034 obrazy (0 nieładujących się), 265 kotwic / 943 linki, PDF 216 stron / 764 obrazy.

## v8 — jeden plik zamiast odesłań + ekrany w naturalnej wielkości (31.07, dziewiąta tura)
- **Ekrany nie są już skalowane**: `figure.shot` ma `width:max-content`, obraz `max-width:none`,
  podpis wyśrodkowany i `position:sticky` (widoczny przy przewijaniu szerokiego zrzutu).
  Ekran szerszy niż kolumna przewija się we własnej ramce, strona nie przewija się poziomo.
  W druku (`@media print`) obraz wraca do `max-width:100%`, inaczej wychodziłby poza stronę.
  Kontrola: 408 figur, 0 pomniejszonych (min. skala 1.00), 200 z przewijaniem własnym.
- **Treść z dokumentów zewnętrznych przepisana do procedury** (wymóg: pełna dokumentacja
  w jednym pliku):
  - `v52_slice()` → nowy rozdział „Zasady szczególne i dopuszczone działania backupowe":
    zasady IVA BACKUP, zasady ATC, tryb backupowy FBA/ATC, tabela scenariuszy S.1–S.13
    (z PROCEDURA_IDCC_TSO_v5_2.html, kotwice z przedrostkiem `v52-`).
  - `docx_html()` → pełna treść **FBA_TSO_NOR_03 v0.21** i **FBA_TSO_BUP_03 v0.31** w rozdz. 11,
    w zwijanych blokach. Obrazy z Worda rozpoznawane po **MD5** i podmieniane na ekrany
    z repozytorium (19/19 dla NOR, 98/100 dla BUP), więc mają podpisy z manifestu; podpis
    „Rysunek N" z Worda trafia przed podpis z manifestu.
  - `przyklady_831()` → katalog 28 stanów AC dla IDCC(a) (`Przyklady_FID1-831.md`) w rozdz. 16.
  - `kreator_idcf()` → procedura ręcznej generacji GLSK/CBCORA/RA (`Procedura_KreatorIDCF…html`).
- **Odesłania zamienione na linki wewnętrzne**: 13 wystąpień „HTML §x" → rozdz. „Zasady
  szczególne", „HTML §8.9" → narzędzie N05, `Przyklady_FID1-831.md` → rozdz. 16.1.
  Zostają wyłącznie odesłania proweniencyjne („Procedura v5.2 §9 R06", „BUP DA §Ryzyko 27"),
  które mówią skąd pochodzi treść, a nie dokąd iść po treść.
- Galerie NOR/BUP zostawione obok pełnych transkrypcji, żeby żaden ekran nie wypadł
  (powtórzenia są dopuszczone).
- Zależność buildu: `python-docx` (obok `markdown`, `openpyxl`, `pillow`).
- Dokument: 909 KB, 591 figur, 1217 obrazów (0 nieładujących się), 276 kotwic / 1041 linków,
  22 rozdziały, PDF **311 stron** / 843 obrazy.

## v8 — styl inżynierski w treściach importowanych + skala druku (05.08, dziesiąta tura)
- **Regresja stylu z dziewiątej tury usunięta.** Przepisanie NOR_03/BUP_03, wycinka v5.2
  i Kreatora IDCF wniosło z powrotem formy bezosobowe, których siódma tura się pozbyła:
  161 × „należy", 27 × „powinien", 15 × „można". Teraz **0** i pilnuje tego asercja w buildzie
  (`form bezosobowych` = 0, inaczej exit 1), bo każdy kolejny import wniesie je ponownie.
- `_rozkaz()` (na tekście węzłów, źródła bez zmian) zamienia „należy [wtrącenie] <bezokolicznik>"
  na tryb rozkazujący z zachowaniem szyku: „należy w polu X wpisać numer" → „wpisz w polu X numer".
  Słownik `ROZKAZ` (71 czasowników) powstał z **wykazu form faktycznie występujących**
  w dokumencie, nie ze zgadywania.
  - Zdanie podrzędne blokuje zamianę (`_PODRZEDNE`): „Lista plików, które należy pobrać"
    zostaje, bo „które pobierz" byłoby błędem. Takie zdania przebudowane ręcznie przez `STYL`
    („Lista plików do pobrania").
  - Dalsze człony wyliczenia odmieniane w miejscu (`_SPOJNIK`), inaczej zdanie zostaje w pół drogi:
    „wpisz … , a następnie kliknąć Apply". Wtrącenie z „należy" albo ze spójnikiem podrzędnym
    wyklucza człon (pułapka: „wgraj pliki, które uprzednio należy pobrać" → „należy pobierz").
  - Łańcuchy telegraficzne (`_STRZALKA`, `_KROK1`): „Działanie: pobrać ZIP → wgrać → uruchomić"
    → „pobierz ZIP → wgraj → uruchom". Dotyczy kart ryzyk, kodów ACK i scenariuszy S.x.
- `STYL` urósł do 60 wpisów (149 trafień). **Każdy wzorzec musi trafić** — `STYL_PUDLA` przerywa
  build, gdy wzorzec rozminie się ze źródłem (poprawka przepadała po cichu; pierwsza wersja
  trzech wpisów nie działała przez `\xa0` i przez to, że `styl()` biegnie przed `_rozkaz()`).
- Przy okazji: 16 surowych `**` z wycinka v5.2 → `<strong>`, literówki transkrypcji
  (możliowości, obliczeńń, MnIO, Mesage Viewer, „od stronu"), spacje przed przecinkiem.
- **PDF drukował się w skali 67 %.** Osiem ekranów Kreatora IDCF traciło klasę `shot`
  (`re.sub(r'class="[^"]*"')` czyścił klasy PO wstawieniu figur), więc zrzuty 1145–1184 px
  wychodziły poza kolumnę. Chrome włączał wtedy shrink-to-fit: strona mieściła viewport
  1112 px w skali 2.0833 zamiast 741 px w skali 3.125, czyli **cały dokument, łącznie z tekstem,
  drukował się o jedną trzecią mniejszy**, a 311 stron brało się właśnie z tego pomniejszenia.
  Po poprawce druk jest 1:1 i ma **450 stron** — to nie jest regresja, tylko właściwa wielkość.
  Diagnoza z nagłówka strumienia strony: `… 0 0 … cm` + `0 0 <szer> <wys> re`.
- Figury wpięte w tok listy dostają `shot fit` (mieszczą się w kolumnie, bez ramki z przewijaniem);
  ramka przewijana zostaje tam, gdzie figura stoi samodzielnie. Build odrzuca figurę bez klasy `shot`.
- Weryfikacja w Chromium: 1217/1217 obrazów wczytanych, 0 błędów konsoli, 0 odpowiedzi ≥400,
  **0 przewijania poziomego także po rozwinięciu wszystkich `<details>`** (wcześniej 298 px).

## v8 — nawigacja po rozdz. 11 i stabilność układu (05.08, jedenasta tura)
- **Rozdz. 11 (walidacja FBA) to 26 % tekstu i 47 % ekranów dokumentu, a miał 2 podtytuły
  w nawigacji i zero kotwic.** Transkrypcje odsyłają same do siebie („postępuj zgodnie z opisem
  w Ryzyko 3"), co przy 130 stronach druku znaczyło przewijanie na oślep.
  - `tabela_ryzyk()` czyta numer → tytuł z tabel o nagłówku „# | Ryzyka" (dokument ma ich kilka;
    wybór po nagłówku, bo tabela kroków procesu też ma numery w pierwszej kolumnie).
  - `kotwice_ryzyk()` nadaje sekcjom kotwice `bup-rN` (tytuły z tabeli pokrywają się co do znaku
    z nagłówkami, bo pochodzą z tego samego pliku Worda) i zamienia odwołania na linki.
    **34 kotwice, 97 linków.**
  - NOR_03 wymienia te same 34 ryzyka co BUP_03 (numeracja i tytuły zgodne co do znaku),
    ale opisuje je tylko BUP_03, więc 42 odwołania z NOR kierowane są do sekcji BUP —
    i tylko wtedy, gdy tytuł pod danym numerem się zgadza (`zapas`).
  - Tabela ryzyk stała się spisem treści rozdziału: tytuł prowadzi do sekcji.
  - PUŁAPKA: pierwsza wersja podmieniała `<td>liczba</td><td>tekst</td>` w całym dokumencie,
    więc linkami do ryzyk stały się nazwy plików i kroki procesu. Podmiana musi biec
    **wewnątrz tabel ryzyk**, a treść komórki musi zgadzać się z tytułem spod tego numeru.
  - Linkujemy całą frazę („Ryzyko 3"), nie samą cyfrę: treść linku będąca liczbą jest dla
    `fix_refs()` odesłaniem do rozdziału i wywala asercję.
- **Skok do kotwicy w zwiniętym `<details>` lądował kilkadziesiąt tysięcy pikseli obok celu**
  (62 kotwice, w tym karty stanów `st-*` linkowane z tabel zdarzeń — defekt był tu od v8).
  Przeglądarka rozwija sekcję, ale przewija przed rozwinięciem. `REVEAL_JS` przewija drugi raz.
- **Wszystkie 1217 obrazów dostało `width`/`height`** (rozmiary są już w manifeście jako `_wh`;
  kafelki i ikony czytane przez `wymiary_pliku()`). Bez tego leniwe ekrany rozpychały treść
  w trakcie czytania i sam `REVEAL_JS` nie wystarczał: cel uciekał w dół po każdym doczytanym
  obrazie (kontrola: 12 kotwic, wszystkie lądują w kadrze; wcześniej `top` rzędu 45 000 px).
- Druk przy skali 1:1 dostał typografię: `break-after:avoid` na h2–h6 (nie tylko h2),
  `orphans/widows`, `thead` powtarzany na każdej stronie, podpis nieodrywany od ekranu.
  450 → 453 strony.
- Nowa asercja: powtórzony `id` przerywa build (przeglądarka skacze zawsze w pierwszy).

## v8 — instrukcja użytkownika CCM wchłonięta do procedury (31.07, dziesiąta tura)
- Audyt źródeł, które nie wchodzą do dokumentu. Wnioski:
  - `CCM_Instrukcja_Użytkownika_Dyspozytora_ID (2).pdf` (50 stron) to jedyne duże źródło poza
    dokumentem, a przycisk „Pomoc" na pulpicie otwiera właśnie ten plik. **Sześć rozdziałów
    instrukcji nie miało odpowiednika** w procedurze.
  - `Drzewka_ryzyk_IDCC.html` (365 tys. znaków, 126 drzewek) pomijamy świadomie: to inna
    prezentacja tych samych danych, które katalog stanów (rozdz. 16) ma już w tabelach.
  - `Procedura_obslugi_punkt_IDCC.html`, `Opisy_plikow_IDCC.html`, `Karty_plikow_FIDx.md`
    są pokryte treścią dokumentu (podział na stanowiska 5/6, opisy w kartach stanów).
  - `Instrukcja_bazodanowca_IDCC.html` dotyczy bazy popupów, nie dyżuru, więc zostaje poza.
- **Pięć nowych czynności ręcznych CCM (13 → 18)**: C.14 praca na kilku pulpitach, C.15 ustawienia
  widoku (tryb edycji, czcionka, szerokość kolumn), C.16 grupowanie obszarów i pozycji plus blokada
  kłódką, C.17 wysyłka wyjątków (FIDx-710_ATC i raporty z Perun) z tabelą sześciu masek przepływów,
  C.18 kontrola rozmiaru pliku i opóźnienia monitorowania ACK. C.13 odchudzone do samej pomocy
  (szerokość kolumn przeniesiona do C.15).
- **Tabela kodów CCM 20–75** (rozdz. 13, kotwica `#ccm-kody`): 23 komunikaty walidacyjne aplikacji
  z kolumną „Reakcja dyżurna". To inny zbiór niż kody ACK z CCCt i dokument mówi to wprost;
  wcześniej były tylko kody 39/40.
- **Mapa pokrycia instrukcji** (`#ccm-pokrycie`, koniec rozdz. 8): 20 wierszy rozdział instrukcji →
  strona → miejsce w procedurze. Dowód, że plik PDF spod przycisku „Pomoc" nie jest już potrzebny.
- **Katalog stanów FID1-921** (rozdz. 16.2, 11 stanów finalnego NTC dla IDCC(a)) z
  `Przyklady_FID1-921.md`; `przyklady_831()` przyjmuje teraz nazwę pliku. Karta uniwersalna
  FIDx-921 podaje same kombinacje kafelków, katalog dodaje ścieżkę postępowania.
- `ctabela()` renderuje tabelę danych wewnątrz czynności (maski przepływów w C.17).
- **Odrzucona ścieżka: dosłowna transkrypcja PDF.** Warstwa tekstowa instrukcji ma artefakty
  justowania („U   żytkowników", „p owoduje", „podejrze nia") — w trybie `layout` widać przerwy,
  w trybie domyślnym są nie do odróżnienia od spacji między wyrazami. Zrzut byłby cofnięciem
  jakości z tur 7–9, więc treść jest przepisana na kroki dyspozytorskie, a nie kopiowana.
  Mapowanie 150 ekranów `screens/ccm/` na strony instrukcji potwierdzone (LCS po wymiarach
  obrazów, 147/147 trafień, numeracja plików idzie zgodnie ze stronami) — przydatne, gdyby
  transkrypcja kiedyś wróciła.
- Weryfikacja w headless Chrome: 1 h1, 22 h2, 597 figur, 1238 obrazów (0 nieładujących się),
  0 martwych kotwic, 0 zagnieżdżonych `<a>`, brak przewijania poziomego przy 1280 px, 0 błędów
  konsoli. Dokument 939 KB, 284 kotwice / 1101 linków wewnętrznych, PDF **323 strony** / 18,0 MB.
- Zależność buildu: bez zmian (`markdown`, `openpyxl`, `pillow`, `python-docx`) — instrukcja PDF
  była czytana tylko na etapie analizy, generator jej nie otwiera.

## v8 — kontrola wydruku: format A4 i skala 1:1 (31.07, jedenasta tura)
- **Wydruk był globalnie pomniejszany o ~35%.** `kreator_idcf()` zdejmował klasy CSS **po**
  wstawieniu figur, więc 8 ekranów Kreatora traciło klasę `shot`, a z nią `max-width:100%`
  w druku. Najszerszy z nich (1897 px) rozpychał układ ponad szerokość strony, a Chrome
  ratował się wpasowaniem całej strony (fit-to-width). Skutek: cały dokument, łącznie z tekstem,
  drukował się w skali ~0,65, a trzy ekrany i tak wychodziły poza margines (str. 260–262).
  Poprawka: klasy zdejmowane **przed** wstawieniem figur. Ekrany wracają do skali 1:1.
- **Format A4** (`@page{size:A4;margin:13mm 11mm}`) zamiast domyślnego Letter, na którym
  szersze tabele traciły margines. Sam A4 to 19 stron mniej niż Letter przy tej samej treści.
- **Zabezpieczenie `main figure img{max-width:100%}`** dla ekranów spoza generatora.
  PUŁAPKA: pierwsza wersja tej reguły brzmiała `main img{max-width:100%;height:auto}` i nadpisywała
  wysokość kafelków (`img.tile` 19×19), przez co tabele stanów puchły o ponad 100 stron.
  Reguła musi być ograniczona do figur i nie może ruszać `height`.
- **Limit wysokości ekranu w druku** (`max-height:185mm`): 33 najwyższe zrzuty nie zajmują już
  całej strony (najwyższy 788 → 525 pkt), reszta bez zmian. Stron z samym ekranem: 101 → 93.
- `iconstrip()` przyjmuje wyłącznie wycinki mikro; szerszy wycinek (np. nagłówek tabeli pulpitu
  993 px, ściskany wcześniej do 132 px komórki) idzie do zwykłej siatki ekranów. Etykieta paska
  („rozmiar rzeczywisty") jest teraz prawdziwa.
- Kontrola wydruku (PyMuPDF): 0 obrazów poza obszarem strony, mediana szerokości dużych zrzutów
  505 pkt przy polu 533 pkt, 315 unikalnych plików obrazów w HTML = 315 obiektów w PDF,
  0 utraconych komórek tabel / podpisów / pozycji list (porównanie tekstu HTML ↔ PDF).
- Sprawdzone też narzędzia do DOCX: `soffice` w tym środowisku nie ma modułu Writer
  (`libreoffice-core` bez `libreoffice-writer`), pandoc nie jest zainstalowany, więc eksport DOCX
  v8 pozostaje niewykonany. Rolę wersji do recenzji pełni warstwa komentarzy w HTML.
- Dokument bez zmian treściowych; PDF **441 stron A4** / 18,4 MB (poprzednio 323 strony Letter
  w skali 0,65).

## v8 — warstwa formalna dokumentu proceduralnego (31.07, dwunasta tura)
Przegląd pod kątem „czy to jest inżynierski dokument proceduralny" wykazał braki warstwy
formalnej przy kompletnej treści. Wszystkie uzupełnione w tej turze.

- **Karta dokumentu** (sekcja przed Częścią I, kotwica `#karta`, BEZ znacznika `§`, więc
  numeracja rozdziałów 1–23 zostaje nietknięta): metryka (11 pól, wypełnia właściciel),
  historia zmian v5.2 → v8.0, zasady stosowania (pierwszeństwo instrukcji ruchowych, tryb
  odstępstwa, zgłaszanie błędów procedury, cykl przeglądu, forma obowiązująca = HTML),
  system oznaczeń (rozdziały, C.x, fazy, A/D/F, P, R/U, kody, scenariusze) oraz tabela
  dokumentów źródłowych (12 pozycji: wersja, data, sposób wykorzystania, rozdział docelowy).
  Rozdz. „Źródła" (1.5) odsyła do karty zamiast powielać listę.
- **Poprawki faktograficzne w cytowaniu źródeł** (znalezione przy budowie tabeli źródeł):
  - BUP_03 cytowany jako **v0.32 z 05.01.2026**, a plik i jego metryka mówią **v0.31
    z 01.08.2025 (Final)**. Poprawione w `frag7_walidacja.html` (3 miejsca).
  - Twierdzenie „zmiana v0.32: dawniej F109" jest nieprawdziwe: v0.31 mówi wprost, że
    **F109 i F308 stosuje się zamiennie** (tak samo F123 i F515). Opis poprawiony.
  - Instrukcja CCM opisywana wersją aplikacji (1.0.15.2) zamiast wersją dokumentu:
    poprawnie **2.6 z 24.03.2026 (aplikacja CCM 1.0.15.2)**, 3 miejsca.
- **Role i eskalacja** (rozdz. 1.4, kotwica `#role`): 9 ról (stanowiska 5 i 6, TSCNET, Coreso,
  USY IDCC, USY ECP/EDX, administrator CCM, PSE Innowacje, CIZ/WPO) z zakresem, momentem
  angażowania i kanałem; drabina eskalacji 3 poziomów z wyzwalaczem, działaniem i terminem
  odniesionym do bramek TET/CET (bez zmyślania czasów reakcji).
- **42 fallbacki rozliczalne**: model `F()` przyjmuje `kto`, `termin`, `kryterium`, `eskalacja`;
  renderowane jako blok `ul.fbpola` pod działaniem. Wartości wyprowadzone z treści działania
  (kto), bramek fazy (termin) i stanu docelowego odpowiadającej czynności D (kryterium);
  8 fallbacków bez czynności PSE ma wprost „Nie dotyczy: brak czynności wykonawczych PSE".
  Build sprawdza komplet pól i przerywa przy braku (`fallbacki rozliczalne: 42 / 42`).
  Uzupełniony też jedyny brakujący stan docelowy czynności (D1.2).
- **Zapisy z dyżuru** (nowy rozdz. 22): karta A.4 jako formularz (11 kolumn z P06, 4 puste
  wiersze, miejsce na podpisy), tabela „kiedy wpis jest obowiązkowy" (8 zdarzeń z linkami do
  czynności), miejsce przechowywania i kontrola zapisów jako pola do uzupełnienia.
  45 odwołań „karta A.4" w tekście prowadzi teraz do formularza (`on_plain_text`, z rozwinięciem
  linku w nagłówkach, żeby nagłówek nie linkował do samego siebie). Checklisty dostały nagłówek
  z polami doba/iteracja/dyspozytor/godzina i miejsce na podpis.
- **Rejestr kwestii otwartych** zastąpił wycinek „TODO" z Inwentarza: 3 rozstrzygnięte + 8
  otwartych, każda pozycja z właścicielem i wskazaniem, czego dotyczy. KW-03 (ścieżka statusu
  ręcznego) rozstrzygnięta treścią instrukcji CCM przepisaną w C.11. **Zero znaków „❓"
  w tekście operacyjnym**: 9 wystąpień zamienionych na odsyłacz `KW-xx` (`kwestie()`), build
  przerywa, gdy w dokumencie zostanie znak zapytania.
- **PDF jako dokument nadzorowany** (`_gen_pdf_chrome.py` + nowa zależność **PyMuPDF**,
  wyłącznie w kroku drukującym; build HTML bez zmian):
  - generator zapisuje `docmap.json` (74 nagłówki h2/h3 w kolejności dokumentu),
  - strony spisu treści rysowane w PyMuPDF (DejaVu, kropki prowadzące) i doklejane na początek,
    numery przeliczone o offset; asercja: nieznaleziony nagłówek = exit 1,
  - żywa pagina: identyfikator i wersja, tytuł rozdziału, „Strona X z Y" (tytuł chowany, gdy
    nie mieści się między etykietą a numerem),
  - zakładki PDF (74) i metadane (tytuł, autor, temat, słowa kluczowe).
  PUŁAPKA: szerokości tekstu trzeba mierzyć `fitz.Font(fontfile=…).text_length`, nie metrykami
  `helv` — inaczej kropki prowadzące wychodzą poza numer strony.
- Kontrola: 455 stron A4, 74 zakładki, **0 pozycji spisu treści niezgodnych z faktyczną stroną**,
  0 stron bez stopki, 0 obrazów poza obszarem strony, 0 utraconych komórek i podpisów
  (HTML ↔ PDF), 24 h2 / 1 h1, 0 martwych kotwic, 0 zagnieżdżonych `<a>`, 0 błędów konsoli.
  Dokument 984 KB, 305 kotwic / 1252 linki wewnętrzne.

## v8 — triage stanów + ostatnie dokumenty źródłowe (31.07, dziesiąta tura)
- **Kategorie działania A–D w katalogu stanów** (`parse_kategorie()`, `kategoria()`, `kat_badge()`).
  Źródło: `Drzewka_ryzyk_IDCC.html` (126 drzewek decyzyjnych per plik, kategorie A OK /
  B MONITORING / C BACKUP WYMAGANY / D KRYTYCZNY). Dopasowanie idzie **po zestawie kafelków**,
  nie po tekście sytuacji: opisy redagowano po wygenerowaniu drzewek, więc po tekście trafia
  tylko 171/313, po kafelkach 313/313. Drzewka rysują pusty kafelek („puste") tam, gdzie
  staticHints ma UNKNOWN, stąd dopasowanie zapasowe po podmianie PUSTE↔UNKNOWN
  (bez niego brakowało 17 stanów).
  - Nowa kolumna „Kategoria" w tabelach stanów, licznik A/B/C/D w nagłówku każdej karty,
    rozdz. 16 otwiera legenda z rozkładem: **A 146 / B 49 / C 92 / D 26** (313 stanów).
  - Wiersze C i D wyróżnione tłem; `data-kat` na `<tr>` (uwaga przy grepie: selektory CSS
    `tr[data-kat="C"]` też się liczą, stąd 316 trafień zamiast 313).
  - Asercja `KAT_MISS` = exit 1: dokument nie pokaże stanu bez triage.
- **Ostatnie dokumenty źródłowe wciągnięte do procedury** (domknięcie zasady „wszystko
  w jednym pliku"):
  - `Przyklady_FID1-921.md` → rozdz. 16.3, katalog 11 stanów Final Intraday NTC dla IDCC(a).
    `przyklady_831()` przemianowane na `przyklady_md(nazwa)` i użyte dwa razy.
  - `Opisy_plikow_IDCC.html` → rozdz. 6.5 „Opisy plików per typ i profil pulpitu": 5 grup
    (2CCT / SFTP / 2MS+MIN / 3COL / SFTP modele), 52 znaczniki profilu; kod w tabeli linkuje
    do karty stanów, źródło do definicji narzędzia.
  - `Procedura_obslugi_punkt_IDCC.html` → rozdz. 22.1 „Obsługa procesu na punkcie": karta
    na stanowisko 5 i 6. `kafelki_inline()` + `KOLOR2ENUM` zamieniają kafelki rysowane w źródle
    stylem inline (`background:#00B050` + znak R/W/!/?) na te same obrazy z `img_ccm/tiles`,
    co w reszcie dokumentu (11 kafelków, 0 pozostałych `span.tt`).
  - `Ryzyka_per_aplikacja_IDCC.md` → rozdz. 12.3 „Ryzyka według aplikacji": 32 karty z 12
    aplikacji, druga oś nawigacji po ryzykach (wejście od strony narzędzia, nie pliku).
    PUŁAPKA kotwic: własne kotwice fragmentu dostają przedrostek `ra-`, bo `#kreator` jest
    zajęte przez rozdział procedury; prefiksowanie musi iść **przed** zamianą odesłań
    zewnętrznych, inaczej złapie świeżo utworzone `#N01`/`#P01`/`#U01`.
    Kotwice kart `<Aplikacja>-Rnn` nadawane z nagłówków (markdown ich nie generuje).
- **Usterka źródłowa v5.2**: w komórkach tabeli scenariuszy zostały nieprzetworzone wyróżnienia
  markdownu (7 miejsc typu `**Zakaz: fallback 20% Fmax z DA.**`) i trafiały do v8 jako gwiazdki.
  `v52_slice()` zamienia je na `<strong>`; build ma asercję na surowy markdown w treści (exit 1).
- Kontrola w przeglądarce (Playwright + Chromium): 0 błędów konsoli, 0 martwych kotwic,
  brak przewijania poziomego przy 1280 px, 313 wierszy z kategorią, 52 znaczniki profilu.
  Obrazy zgłaszane jako „niekompletne" to lazy-loading poniżej ekranu, pliki istnieją.
- Dokument: 1022 KB, 325 kotwic / 1251 linków wewnętrznych (0 martwych), 1228 obrazów,
  232 tabele, PDF **325 stron** / 18,8 MB.
- Zależność kontroli: `playwright` (Chromium z `/opt/pw-browsers`, `CHROME_BIN` dla PDF).

## v8 — instrukcja użytkownika CCM i rzeczywiste pulpity (31.07, jedenasta tura)
- **`CCM_Instrukcja_Użytkownika_Dyspozytora_ID (2).pdf` (50 stron) przepisana do rozdz. 8.3**
  (`instrukcja_ccm()`, zwijany blok). To źródło rozstrzygające dla obsługi aplikacji w sprawach,
  których 13 czynności C.1–C.13 nie opisuje: komunikaty walidacyjne z kodami błędów, wyjątki ACK,
  powiadomienia przeglądarki, ustawienia widoku, wysyłka po CET, wysyłka wyjątków Perun/IVA.
  - **Ekrany trafiają dokładnie tam, gdzie stoją w oryginale.** `screens/ccm/*` zostało w swoim
    czasie wycięte z tej właśnie instrukcji, więc `dopasuj_ekran()` (rozmiar + miniatura 16×16
    w skali szarości) dopasowuje **147/147 obrazów z odległością 0**. MD5 nie działa, bo PDF
    trzyma obrazy przekodowane. Dopasowanie po tekście podpisów odpadło: trafiało 43/86
    i myliło rysunki (dwa różne podpisy wskazywały ten sam plik).
  - Struktura z rozmiarów czcionek: 18/24/28 pt to rozdziały, 13,6/14 pt **pogrubione** to
    podrozdziały. 12 pt pogrubione NIE tworzy nagłówka (bywa w środku zdania i w główkach tabel).
    PUŁAPKA: podrozdział bywa w **środku** bloku PDF razem z sąsiednim akapitem
    („Walidacje wysyłanych plików z poziomu CCM"), więc blok tniemy na odcinki nagłówek/treść,
    a nie tylko odcinamy początek. Wynik: 8 h4 + 15 h5, zgodnie ze spisem treści instrukcji.
  - Tabele przez `page.find_tables()` (3 szt., w tym **24 kody błędów walidacyjnych** wysyłki
    i pobrania); bloki tekstu leżące w obrysie tabeli są pomijane, inaczej treść dublowałaby się.
  - Podpis „Rysunek N" (9 pt) trafia do `figcaption` przed opisem z manifestu, nie do treści.
    Mikroikony (`is_micro`) idą do paska `iconstrip` w rozmiarze rzeczywistym, nie jako figury.
  - Zależność buildu: `pymupdf` (obok `markdown`, `openpyxl`, `pillow`, `python-docx`).
- **Rzeczywiste pulpity per iteracja** z `Pulpit IDCC CCM.docx` (5 obrazów, których nie było
  w manifeście) wyciągnięte do `screens/pulpit/` i opisane w `screens_manifest.json` (309 → 314):
  `pulpit-idcc-a` (nagłówek z Business Day i 3 wiersze IDCC(a)), `pulpit-idcc-b/c/d`
  (pełne sekcje iteracji z kodami, bramkami i wersjami), `pulpit-ida3` (wiersz AC FID2-831).
  Wpięte w rozdz. 3: IDCC(a) pod tabelą układu, pozostałe w nowym punkcie „Podstawienie
  na rzeczywistym pulpicie" (3.4), jako materiał porównawczy do tabeli uniwersalnej.
- **Sprawdzone i świadomie pominięte źródła**: `Procedura_procesu_IDCC.html` (kompilacja
  dokumentów już wciągniętych: Inwentarz, Opisy plików, KreatorIDCF, baza ryzyk),
  `AC manuall ZP.docx` (3 zdania, treść już jest w procedurze narzędziowej ZP, a 3 ekrany
  w repozytorium), `1324885242_….pdf` (proces wytwórczy PSE Innowacje, nie treść operacyjna),
  `Instrukcja_bazodanowca_IDCC.html` (zasilanie bazy popupów, nie dyżur),
  `Karty_plikow_FIDx.md` (szkic 2/4 i 0/23 kart).
- Niewpięte pozostają dwa ekrany i oba słusznie: `ac_zp/image3` (blurred, tekst nieczytelny)
  i `bup/image73` (przycisk X bez kontekstu).
- Dokument: 1098 KB, 700 figur, 1383 obrazy (0 nieładujących się), 327 kotwic / 1252 linki
  (0 martwych), 235 tabel, 0 błędów konsoli, PDF **365 stron** / 19,7 MB.

## v8 — półpauzy, kotwice procedur źródłowych, skorowidz BUP (05.08, dziesiąta tura)
- **Reguła „bez długich myślników" objęła też półpauzę `–`.** `nodash()` działał wyłącznie na
  pauzie `—`, więc treść wciągnięta z Worda w turze dziewiątej (NOR_03, BUP_03) wnosiła 176
  półpauz w roli separatora zdania, obok zera pauz. `_endash_text()` zamienia je na pauzę przed
  regułami `_nodash_text()`, czyli „etykieta – opis" → dwukropek, wtrącenie → przecinek.
  Nietknięte zostają trzy rodzaje wystąpień:
  - zakresy bez spacji (`U01–U23`, `IDCC(b)–(e)`, `50Hertz–PSE`), 75 sztuk,
  - zakresy kod – kod (`ID2_1 – ID2_25`) rozpoznawane po zgodnym wzorcu cyfr (`_ksztalt()`),
  - wartości wpisywane albo wybierane w narzędziu, w cudzysłowie: „Process failed – v1",
    „310 – Individual CB Validation". Podmiana zepsułaby polecenie dla dyspozytora.
  PUŁAPKA: spacje wokół myślnika siedzą w lookaround, więc przy szukaniu sąsiednich słów trzeba
  `rstrip()`/`lstrip()` — bez tego `\S+$` nie trafia i zakres kod – kod dostaje dwukropek.
  Wynik: 165 poprawek, w dokumencie zostało 11 wystąpień (8 wartości UI + 3 zakresy).
- **Procedury źródłowe mają kotwice i zachowaną hierarchię.** `docx_html()` dostał parametry
  `prefiks` i `spis`: każdy nagłówek Worda dostaje kotwicę `nor03-…`/`bup03-…` z tytułu
  (`slug()`), a struktura wraca do wywołującego. Poziomy Worda 1–3 → h4–h6, poziomy 4–5 →
  `p.podkrok`. Wcześniej `min(6, …)` sklejał poziomy 3, 4 i 5 do h6, przez co pięć kroków
  rozwiązania scenariusza „Brak działania sFTP" wyglądało na osobne scenariusze.
- **Skorowidz awaryjny objął awarie walidacji domeny FBA.** Rozdz. 14 dzieli się na 14.1 (objawy
  na pulpicie, 42 fallbacki przy fazach) i 14.2 (29 scenariuszy z BUP_03: MinIO, Perun4V,
  Connector 2.0, Core CC Tool, raport CCA, CCM). Wcześniej te scenariusze były w dokumencie,
  ale wyłącznie wewnątrz zwiniętego bloku z całą procedurą źródłową, więc po objawie nie dało
  się do nich trafić. Kolumna „Obszar" bierze dopisek z tytułu: DA 12, LTA 10, Raport CCA 2,
  CCM 1, cały proces 4.
- **Skok do kotwicy w zwiniętym `<details>`** obsłużony skryptem (`ROZWIJANIE`): przy zmianie
  hasha i przy wejściu z hashem w adresie otwierają się wszystkie nadrzędne `<details>`.
  Naprawia 11 linków, które już wcześniej prowadziły donikąd (karty stanów `#st-…` z wycinków
  pulpitu per zdarzenie) poza Chrome; razem z nowymi to 40 kotwic.
- Build pilnuje teraz także **zdublowanych kotwic** (exit 1) — kotwice z tytułów mogłyby
  kolidować, a przeglądarka skacze wtedy do pierwszego wystąpienia.
- Kontrola w przeglądarce (Chromium, 1280 px): 0 błędów konsoli, 0 nieudanych żądań,
  1217 obrazów bez błędu ładowania (576 to `loading="lazy"` w zwiniętych blokach, nietknięte),
  40/40 kotwic w `<details>` widocznych po skoku, 29/29 linków skorowidza FBA trafia w treść
  rozwiązania, brak przewijania poziomego.
- Dokument: 922 KB, 337 kotwic (0 zdublowanych) / 1102 linki wewnętrzne (0 martwych),
  22 rozdziały, PDF 311 stron / 17,8 MB.

## v8 — scalenie czterech równoległych gałęzi (06.08, tura scalająca)
Cztery PR-y (#10, #11, #12, #13) odbiły się od tego samego commita `main` i każdy przebudował
generator, więc scalenie wymagało rozstrzygnięć merytorycznych, nie tylko tekstowych.

- **Instrukcja użytkownika CCM była zrobiona dwa razy, dwoma sposobami.** #10 przepisał ją
  dosłownie z PDF (`instrukcja_ccm()`, 147 ekranów dopasowanych po miniaturze), #11 odrzucił tę
  drogę i przepisał treść na czynności C.14–C.18 plus tabelę kodów CCM 20–75 i mapę pokrycia.
  Zarzut #11 (warstwa tekstowa PDF zepsuta justowaniem: „U żytkownik", „p owoduje") sprawdzony
  na wyniku #10: **0 wystąpień**, transkrypcja jest czysta. Obie wersje zostają, bo dają różną
  treść: czynności prowadzą przez dyżur, transkrypcja rozstrzyga w sprawach, których czynności
  nie opisują.
- **Katalog stanów FID1-921 też powstał dwa razy.** Zostaje `przyklady_md()` z #10 (parametr
  nazwy pliku obsługuje oba katalogi), z #11 dochodzi dynamiczny licznik stanów i odesłanie do
  karty uniwersalnej FIDx-921, opis rozdziału łączy oba.
- **Duplikaty czysto techniczne zredukowane do jednej implementacji**: rozwijanie `<details>`
  przy skoku (#12 i #13; zostaje `REVEAL_JS` z #12, bo przewija drugi raz po rozwinięciu),
  asercja powtórzonego `id` (#12 i #13), naprawa skali druku w `kreator_idcf()` (#11 i #12;
  zostaje wariant #12 z klasą `shot fit`).
- **Dwie interakcje, których żadna gałąź nie mogła zobaczyć osobno:**
  1. `kotwice_ryzyk()` (#12) dopasowywało nagłówki wzorcem **bez atrybutów**, a `docx_html()`
     (#13) nadaje im teraz `id` z tytułu. Po scaleniu żadne z 34 ryzyk nie dostałoby kotwicy,
     a 97 odwołań „Ryzyko N" przestałoby działać **bez śladu w buildzie** (link po prostu nie
     powstaje, więc asercja martwych kotwic milczy). Wzorzec przepuszcza teraz atrybuty, a numer
     ryzyka dostaje osobną kotwicę `<a id>` przed nagłówkiem. Ryzyka podnumerowane (poziom Worda
     4–5, u nas `p.podkrok`) mają własny przebieg dopasowania, inaczej ginęło 5 kotwic i 15 linków.
  2. Asercja „zero form bezosobowych" (#12) trafiła na transkrypcję instrukcji CCM z #10:
     21 wystąpień. `_CEL` obsługuje zdanie celowe otwierające zdanie („Aby zamknąć okno należy
     kliknąć" → „Aby zamknąć okno, kliknij"), które jest poprawnym rozkaźnikiem, w odróżnieniu
     od zdania względnego blokowanego przez `_PODRZEDNE`. Reszta przez `STYL`.
     Podobnie asercja „zero znaków zapytania" (#11) trafiła na kwestię otwartą z materiału #10:
     skierowana do rejestru jako KW-07, zamiast osłabiania asercji.
- **Usterka znaleziona przy okazji (pochodzi z #10)**: w `ryzyka_per_aplikacja()` podmiana
  otwierającego `<h1>` wymagała numeru w tytule, a zamykający `</h1>` leciał bezwarunkowo, więc
  „Podsumowanie agregacji" dawało `<h1>…</h4>` i drugi h1 w dokumencie.
- Wygenerowane pliki nigdy nie były scalane tekstowo, tylko przebudowywane z połączonego
  generatora po każdym kroku.
- Stan po scaleniu: **24 rozdziały**, 18 czynności ręcznych, 313 stanów z triage A–D, rejestr
  kwestii otwartych, 450 kotwic / 1601 linków wewnętrznych (0 martwych), 1404 obrazy
  (0 nieładujących się), 0 form bezosobowych, 0 błędów konsoli, brak przewijania poziomego
  także po rozwinięciu wszystkich `<details>`. HTML 1198 KB, PDF **543 strony** A4 / 22,4 MB
  ze spisem treści i 81 zakładkami.

## Stan
Generator staticHints zakończony (80 kodów / 965 stanów po aktualizacji 14.07 — 32 → 29; katalog używa 71).
Dokument v6 (HTML master, ~1,21 MB) FINALNY po QC tekstowo-wizualnym + feedback Maria Rutkowska:
usunięto z staticHints 3 niemożliwe stany GLSK (SUCCESS+FAILURE, SUCCESS+ACKNOTRECEIVED, SUCCESS+EXCEEDED).
Eksport DOCX/PDF — do zrobienia.

## Pliki kluczowe
- Generator: `_build_statichints.py`
- Wynik dla CCM: `CCM/staticHints-IDCC-all.txt`
- Źródło danych: `Stany_kafelkow_per_plik_IDCC.xlsx`
- Wzór formatu: `CCM/staticHints-przyklad-dla-FID1-831.txt`
- Procedura: `PROCEDURA_IDCC_TSO_v5_2.html`
## Sesja: 2026-06-25 15:12:44
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-06-26 02:44:44
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-06-26 02:52:32
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-06-26 03:00:22
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-06-26 03:02:17
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-06-26 03:20:49
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 12:15:36
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 12:25:32
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 17:07:04
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 22:31:27
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 22:46:26
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

## Sesja: 2026-07-14 22:55:14
Katalog: /Volumes/SSD/CLAUDE_WORK/Procedura

