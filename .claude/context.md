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
  - Podpis „Rysunek N" (9 pt) trafia do `figcaption` przed opisem z manifestu, nie do treści
    (88 ze 104 figur). Rozpoznanie **na poziomie linii, nie bloku**: podpis bywa w jednym bloku
    z sąsiednim akapitem i wtedy `max(rozmiar)` bloku wynosi 12, więc filtr blokowy go przepuszczał
    i „Rysunek 55: …" lądowało w treści (7 miejsc). Długi podpis łamie się na kilka linii 9 pt,
    więc kolejne linie doklejamy, a pierwotną postać figury trzymamy w `FIGURY[i]`, żeby doklejenie
    nie nakładało się na poprzednie.
    Mikroikony (`is_micro`) idą do paska `iconstrip` w rozmiarze rzeczywistym, nie jako figury.
  - Wyraz przeniesiony przez łamanie wiersza sklejany z powrotem („usy-fbcore- dataflowgw").
    UWAGA przy pomiarach jakości: zamiana znaczników na spację (`<[^>]+>` → `' '`) sama tworzy
    ciągi spacji, więc „podwójne spacje" trzeba liczyć na źródle HTML, nie na tak odtagowanym tekście.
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

## v8 — przegląd rozdział po rozdziale (31.07, dwunasta tura)
- **16 martwych odsyłaczy do plików obok dokumentu** (`Inwentarz_IDCC.html#N08`,
  `Przyklady_FID3C-607_popup.html`, `Karta_ryzyk_IDCC.md`, `Ryzyka_per_aplikacja_IDCC.md#xbid`
  i inne). Każdy import wnosi takie linki, więc zamiast łatać fragmenty osobno działa teraz
  `wewnetrzne_odsylacze()` na gotowym HTML: mapa `_PLIK2KOTWICA` przekłada nazwę pliku
  na kotwicę wewnętrzną, a `ETYKIETY` podmienia etykiety, które były nazwą pliku
  („patrz Przyklady_FID1-831.md" → „patrz katalog stanów AC dla IDCC(a)").
  Wyjątek: `Przyklady_FID1-831` idzie do `#stany-831`, nie do `#st-FIDx-831`, bo karta
  uniwersalna opisuje iteracje śróddzienne, a nie IDCC(a).
  Asercja: `href` inny niż `#`, `http(s)` lub `mailto:` kończy build kodem 1.
- **Karty stanów dostały własny nagłówek** (17.2 „Karty stanów per kod uniwersalny").
  Wcześniej 24 karty i 313 stanów, czyli zasadnicza treść rozdziału, wisiały pod nagłówkiem
  legendy kategorii: 296 KB pod pozycją nawigacji „Kategorie działania A–D", a sam katalog
  nie miał żadnego wpisu w nawigacji. Kontrola w przeglądarce potwierdza rozdzielenie
  (treść pod legendą: 92 288 → 615 znaków).
- **Siedem rozdziałów otwierało się na zimno** tabelą, listą albo cytatem, bez powiedzenia
  czym rozdział jest: 4 (legenda), 11 (walidacja FBA), 13 (kody ACK), 18 (procedury P01–P06),
  19 (narzędzia), 20 (dane referencyjne), 21 (szablony maili). Każdy dostał `div.lead`
  ze zdaniem wiodącym i `ul.kv`, w konwencji z siódmej tury.
  Rozdziały 1, 3, 5 i 7 zostają bez osobnego wstępu świadomie: ich nagłówek prowadzi wprost
  do numerowanego podrozdziału, który ma własny tekst wprowadzający.
- Rozdz. 13 odsyła teraz do tabeli komunikatów walidacyjnych w instrukcji CCM (rozdz. 8.1);
  wcześniej dodana w jedenastej turze treść nie była z niego dostępna.
- **Formy bezosobowe w rozdz. 8 i 11 zostają** (33 i 195 wystąpień). To dosłowne przytoczenia
  NOR_03, BUP_03 i podręcznika CCM; redakcja fałszowałaby cytat. Wstęp rozdz. 11 mówi to wprost.
  Reguła `STYL` z siódmej tury dotyczy tekstów autorskich i krótkich wtrętów, nie transkrypcji.
- Narzędzie przeglądu: `qc_rozdzialy.py` (scratchpad) liczy per rozdział objętość, ekrany,
  tabele, pozycje list, obecność wstępu, akapity dłuższe niż 230 znaków i formy bezosobowe.
- **Skorowidz awaryjny dostał drugą oś: objaw dotyczący narzędzia** (`render_skorowidz_narzedzia()`,
  32 wiersze z kart per aplikacja). Dotąd rozdz. 14 zawierał wyłącznie 42 objawy przypięte
  do kroku iteracji, więc dyspozytor, któremu padło całe narzędzie („nie loguję się do CCM",
  „Perun4V nie liczy"), nie miał czego szukać w części awaryjnej: te ryzyka leżały w części
  o ryzykach (12.3). Rozdział ma teraz dwa podrozdziały i wstęp rozróżniający oba przypadki.
  PUŁAPKA (ta sama co w ósmej turze): na etapie generowania separatorem w nagłówkach kart
  jest jeszcze **długi myślnik**, dwukropek robi dopiero `nodash()` na końcu budowy.
  Wzorce wycinające kod ryzyka i kod narzędzia muszą dopuszczać `—`, inaczej w kolumnie
  „Objaw" zostaje przedrostek („CCM-R01: Brak dostępu do CCM"), a w kolumnie narzędzia wisi
  osierocony dwukropek.
- Dokument: 1106 KB, 330 kotwic / 1308 linków (0 martwych, 0 wychodzących poza dokument),
  1383 obrazy, 236 tabel, 0 błędów konsoli, PDF **367 stron**.

## v8 — poprawki rozdział po rozdziale, część I (07.08, trzynasta tura)
- **Rozdz. 1.4 „Źródła" przebudowane na tabelę proweniencji** (dokument źródłowy → co z niego
  pochodzi → gdzie w procedurze, 15 wierszy). Lista nie była aktualizowana od dziesiątej tury,
  więc brakowało w niej drzewek ryzyk, ryzyk per aplikacja, opisów plików, przykładów FID1-921,
  zrzutów pulpitu i procedury obsługi punktu. Teraz każdy wiersz linkuje do rozdziału,
  w którym treść wylądowała, więc proweniencję da się sprawdzić w oryginale.
  Wersja instrukcji CCM (v2.6) zweryfikowana w metryce PDF, zgadza się.
  UWAGA: link tekstem „rozdz. 3.3" do `#s2-realne` odrzuciła asercja odwołań liczbowych,
  bo to nagłówek nienumerowany. Zamieniony na link tekstowy (ten sam wzorzec co w szóstej turze).
- **Błąd budowy: `bpd_punkty()` łamało zdanie w środku nawiasu.** Reguła nadająca etykietę
  „Bramki" ciągowi „TET gg:mm, CET gg:mm" (siódma tura) trafiała także w nawias
  („… → CCM; TET 13:40, CET 14:20)"), przez co jeden akapit kończył się niedomkniętym „(",
  a następny zaczynał od osieroconego „)". Cięcie pomija teraz dopasowania wewnątrz nawiasu.
- Kontrola nawiasów w całym dokumencie: 13 rzekomych niebilansów to znaczniki wyliczeń
  („a)", „1)"), a nie usterki. Realny tryb awarii to **niedomknięty nawias otwierający**;
  po naprawie zostają 3 i wszystkie pochodzą z samych NOR_03/BUP_03. Zostają bez zmian,
  bo transkrypcja jest dosłowna, ale build wypisuje ich liczbę w podsumowaniu, żeby wzrost
  oznaczał nową usterkę generatora (asercja byłaby fałszywym alarmem na wiernym cytacie).
- Narzędzie przeglądu: `czytaj.py` (scratchpad) zrzuca rozdział jako czytelny tekst
  do przeglądu redakcyjnego.

## v8 — poprawki rozdział po rozdziale, część II (07.08, czternasta tura)
- **Błąd merytoryczny: katalog stanów FID1-831 opisany jako 28 stanów, a ma 38.**
  Liczba była wpisana ręcznie w trzech miejscach (wstęp rozdz. 17.3, etykieta bloku zwijanego
  oraz tekst zaimportowany z Inwentarza w rozdz. 3.4). Źródło `Przyklady_FID1-831.md` zawiera
  38 stanów w podziale: A 24 (14 + 10), B 3, C 10, D 1.
  Teraz liczy je `liczba_stanow()` ze źródła, więc nie mogą się rozjechać.
  PUŁAPKA przy liczeniu: nagłówki stanów mają w tym pliku **różny poziom** (`###` dla kategorii A,
  `##` dla pozostałych), więc `grep '^## Stan'` daje 14 zamiast 38. Wzorzec musi dopuszczać
  poziomy 1–4 i opierać się na samym „Stan N:".
  Wystąpienie w tekście zaimportowanym poprawiane jest na wyjściu (`re.subn` po `N_831`),
  źródłowy Inwentarz zostaje bez zmian.
- Rozdziały 3–6 poza tym bez zastrzeżeń: legenda, macierz bramek, identyfikatory i opisy
  plików per profil czytają się spójnie, liczby zgadzają się z danymi.
- Kontrola liczb w dokumencie: pozostałe wielkości („24 karty / 313 stanów", „32 ryzyka
  z 12 aplikacji", 42 fallbacki w skorowidzu, liczby stanów w kartach) są generowane z danych,
  więc nie wymagają pilnowania.

## v8 — poprawki rozdział po rozdziale, część III (07.08, piętnasta tura)
- **Trzy fazy nie miały ani jednego ekranu**, mimo że ich kontrola opiera się na odczycie
  z pulpitu: A1 (Distribution of Initial Data), A3 (Individual CB and ATC validation)
  i F6 (ID ATC Extraction i finalne NTC). F6 jest o tyle dotkliwe, że wytwarza finalne NTC
  publikowane do XBID, czyli wynik całej iteracji.
  Każda dostała ekrany dobrane do swojej kontroli: wiersz pulpitu z właściwą pozycją,
  menu odczytu informacji o pliku, katalog MinIO z fallbacku, dymek kolumny sFTP/ZP.
- **A6 zostaje bez ekranu świadomie**: zmiana parametrów rLTAincl/rAmrId to krok
  administracyjny poza dyżurem (D-14 / D-7 / D), bez odpowiednika na pulpicie.
- Przegląd kompletności faz (bramki, fallbacki, ekrany) potwierdza resztę: 6 faz grupy I
  i 8 faz grupy II, 42 fallbacki, tabele bramek wszędzie tam, gdzie faza ma bramkę.
  Fazy bez tabeli bramek to F0 (przygotowanie dyżuru), F7 (zamknięcie), A1 i A6, czyli kroki
  nieobjęte TET/CET.
- Dokument: 1390 obrazów, 0 martwych kotwic, 0 błędów konsoli.

## v8 — poprawki rozdział po rozdziale, części IV–VI (07.08, szesnasta tura)
- **Checklista dyżuru pomijała pozycję `DACF_IGM_UCT` (24 modele IGM)**, jedyną pozycję
  występującą tylko w IDCC(b), z bramką TET 20:00 / CET 20:19. Rozdz. 3 opisuje ją jako
  obowiązkową, a checklista przechodziła od razu do GLSK i CBCORA. Dodana.
  Kontrola systemowa (porównanie pozycji poziomu 1 z `PULPIT` i `PULPIT_A` z treścią
  checklisty) potwierdza, że po tej poprawce pokryte są **wszystkie** pozycje obu pulpitów.
- Spójność kodów w całym dokumencie: 23 kody U, 29 R, 6 P, 22 N; **zero wzmianek w tekście
  bez definicji** i zero martwych kotwic.
- Kontrola pustych bloków: 0 pustych tabel, 0 pustych `<details>`, `<ul>`, `<p>`
  i 0 figur bez podpisu.
- Rozdz. 15 sprawdzony pod kątem wycinków pulpitu per zdarzenie: 31 kafelków graficznych
  w sekcji, puste komórki to kolumny niemonitorowane dla danej pozycji, nie brak danych.
  (Przy przeglądzie tekstowym łatwo je wziąć za lukę, bo `<img>` znika przy odtagowaniu.)
- Dokument: 331 kotwic / 1333 linki (0 martwych), 1390 obrazów, 0 błędów konsoli,
  PDF **370 stron**.

## Stan
**Dokument bieżący: v8** (`_build_procedura_v8.py` → `PROCEDURA_IDCC_TSO_v8.html`, master).
v6 i v7 zamrożone, zostają na dysku jako historia. Wszystkie dokumenty źródłowe z repozytorium
są albo wciągnięte do v8, albo świadomie pominięte z uzasadnieniem (patrz jedenasta tura).
Eksport: PDF przez `_gen_pdf_chrome.py` (365 stron). DOCX dla v8 nie istnieje;
`_build_docx.py` obsługuje v6.

Generator staticHints zakończony (80 kodów / 965 stanów po aktualizacji 14.07 — 32 → 29; katalog v8 używa 24 kodów uniwersalnych / 313 stanów).
Po feedbacku Marii Rutkowskiej usunięto z staticHints 3 niemożliwe stany GLSK
(SUCCESS+FAILURE, SUCCESS+ACKNOTRECEIVED, SUCCESS+EXCEEDED).

Asercje pilnujące jakości przy każdej budowie (każda kończy build kodem 1):
martwe kotwice, zagnieżdżone hiperłącza, surowy markdown w treści, stan bez kategorii A–D,
kolumny pulpitu niezgodne z profilem, brakujące pliki obrazów, odwołanie liczbowe
do nienumerowanego celu, nieprzetworzony znacznik `§` w nagłówku.

Zależności buildu: `markdown`, `openpyxl`, `pillow`, `python-docx`, `pymupdf`.
Kontrola w przeglądarce: `playwright` + Chromium. PDF: `CHROME_BIN`.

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

