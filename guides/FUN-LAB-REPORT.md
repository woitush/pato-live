# Operacja FUN LAB: raport

Gałąź `experiment/pato-fun-lab`, oddzielny worktree `outputs/pato-fun-lab`.
Baza: `origin/main` = **e041f8f** (14.12.2026). Nic nie trafiło do `main`; o scaleniu decyduje właściciel.

**Dlaczego ta baza.** Gałąź `feature/editorial-scenarios` (43a1274) nie jest przodkiem `main`, ale jej treść już tam jest: commit 8dc6644 („Integrate editorial reform…”) wnosi te same pliki (`editorial.py`, `editorial_stories.py`, `tools/press_stories.py`, wątki, przełącznik gazet). Baza na `main` daje więc całą reformę gazet bez scalania cudzej gałęzi.

## 1. Pierwsze wrażenia

Obejrzane w przeglądarce: wbudowane demo (`run.py --demo`), dwa izolowane fikstury z tej gałęzi (długa historia z przerwą, świeża agencja), wszystkie widoki, PL i EN, oba motywy (Mission Control, Retro) oraz szerokości 1440 px i 375 px.

**Mocne strony**
- **Gazeta jest najlepszą częścią PATO.** Dwie redakcje (urzędowy PATO Official i brukowy Kerbin Times) działają na granicy faktu i satyry. Depesza „Fakty z telemetrii” stoi zawsze nad felietonami. Rzeczniczka Grażyna Pułap, Departament Odpowiedzialności Rozproszonej i „Atmosfera prosi o resztę liczb” to humor, który rośnie razem z kroniką.
- **Transmisja i Atlas** wyglądają jak prawdziwe centrum kontroli lotów: wykresy według fazy lotu, minimapa, mapa powierzchni Munu.
- Dobrze pilnowana jest granica faktu i fikcji: znaczek DEMO, „schemat, nie skala”, „fakt z telemetrii” / „satyra redakcji”.

**Najsłabsze miejsca**
1. **Gdy nikt nie leci, czyli przez większość czasu, Przegląd jest martwy.** Ramka „Podczas Twojej nieobecności” przy powtórnej wizycie zajmuje cały pierwszy ekran telefonu i mówi tylko: „nie przybyło żadnych zdarzeń” (`before-mobile-away.jpg`). Po przerwie pokazuje te same 5 wierszy co panel „Ostatnie wydarzenia” niżej, czyli zero opowieści.
2. **Katastrof nie widać poza Kroniką i Gazetą.** W fikcyjnej kampanii było 12 katastrof, a „Dorobek agencji” pokazuje tylko starty, orbity i lądowania. Najzabawniejszy fakt agencji jest ukryty.
3. **Błąd w faktach:** „Ciała w kronice” liczyło tylko ciała z wczytanej strony kroniki. W fikstorze brakowało Munu, choć było tam lądowanie (`before-record.jpg`). „Najmiększe lądowanie” też pochodzi z jednej strony, a nie mówiło o tym.
4. **Kronika i Gazeta są połączone w jedną stronę.** Gazeta ma link „Zapis lotu w Kronice”, ale z karty w Kronice nie da się przejść do numeru gazety o tym zdarzeniu. Wycinek z prasy na Przeglądzie otwierał Gazetę od góry, a nie na swoim numerze.
5. **Misje** to jedna karta na pustej stronie („Czekamy na gospodarza”): ani klimatu, ani nic do roboty dla widza.
6. Drobne: przy statusie misji „Mewa …, Bocian …” wielokropki są nieczytelne; w „Ostatnio widziani” pusta sytuacja pokazuje „—”.
7. **Zasada płci:** zdanie w gazecie brzmiało „Gratulacje przesłał też drugi pilot, {pilot}, który latał…”, więc przypisywało płeć. Poprawione.

**Niewykorzystane okazje:** Dwie, które zrealizowałem:
- Kronika już zna „pierwszą wizytę” na każdym ciele (pole `bodies`: kto, czym i kiedy), ale nigdzie tego nie pokazywała.
- Gazeta już ocenia wagę każdego numeru (`tier`), a Przegląd z tego nie korzystał.

## 2. Eksperymenty zatrzymane (commit b76afd9)

Wszystkie korzystają z danych, które przeglądarka już dostaje. Nie ma nowego endpointu, zależności ani podsystemu. Jedyne dodatkowe zapytanie to istniejące `/api/v1/events?kind=crash`, wysyłane raz i tylko wtedy, gdy ostatniej katastrofy nie ma na wczytanej stronie.

### A. Tablica BHP „X dni bez katastrofy”
Zielona emaliowana tablica z hali produkcyjnej w panelu „Dorobek agencji”.
- **Fakty z kroniki:** liczba dni od ostatniej potwierdzonej katastrofy, jej statek, pilot i data oraz liczba katastrof w kronice.
- **Satyra (oznaczona ✎):** jedna z pięciu kwestii Działu BHP, zmieniana raz na dobę.
- W dniu katastrofy tablica robi się czerwona, a cyfry trzy razy migają (tylko gdy użytkownik nie wyłączył animacji).
- Gdy kronika nie ma katastrof: „0 katastrof w kronice”.
- Pusta agencja: „Licznik ruszy z pierwszym startem”.

Dlaczego to bawi: porażki są w KSP główną rozrywką, a tablica robi z nich wspólny licznik, który obaj piloci będą chcieli „zepsuć” albo obronić. Dobrze działa też przy długiej przerwie: rekord bezpieczeństwa rośnie, bo nikt nie lata, i tablica sama to wyśmiewa.
Zrzuty: `after-record.png`, `after-mobile-record.jpg`.

### B. Paszport agencji
Zamiast pigułek „Ciała w kronice”: pieczątka na każde ciało niebieskie, przekrzywiona jak w paszporcie. Na pieczątce jest najlepszy rodzaj wizyty (lądowanie > wodowanie > orbita > start), kto był pierwszy i kiedy.
- Ciało „zwiedzone” tylko przez katastrofę dostaje czerwoną przerywaną pieczątkę **„wizyta nieplanowana”**.
- Paszport bierze dane z całej kroniki (`archive.bodies`), więc **naprawia też błąd z punktu 3**.
- „Najmiększe lądowanie” mówi teraz uczciwie: „z wpisów na tej stronie kroniki”.

### C. Biurko powrotu („Podczas Twojej nieobecności”)
- **Bilans przerwy:** liczba zdarzeń według rodzaju („Start ×7 · Katastrofa ×1”); katastrofa ma czerwoną obwódkę. Każdy chip otwiera Kronikę z tym filtrem.
- **Nagłówek przerwy:** najważniejszy felieton z czasu nieobecności, wybrany według oceny redakcji (`tier`), z przyciskami „Czytaj w Gazecie” i „Powtórka”. Lista zdarzeń jest krótsza (4 zamiast 6).
- **Gdy nic się nie wydarzyło:** zamiast samego „nic nowego” pojawia się **„Z archiwum na dziś”**, czyli jeden numer Kerbin Times dziennie. Daje to powód, żeby zajrzeć jutro, bez liczników i powiadomień, które naciskają.

Zrzuty: `before-away.jpg` → `after-away-tally.jpg`, `after-away-archive.jpg`, `after-away-en-retro.jpg`, `before-mobile-away.jpg` → `after-mobile-away.jpg`.

### D. Kronika ↔ Gazeta
- Karta zdarzenia w Kronice ma przycisk **„Co na to prasa”**, gdy redakcja coś o nim napisała. Zdarzenie bez numeru (złożone do podsumowania wieczoru) uczciwie go nie ma.
- Wszystkie linki do prasy (wycinek na Przeglądzie, biurko powrotu, Kronika) otwierają Gazetę **na właściwym numerze** i podświetlają go, zamiast otwierać ją od góry.

Zrzuty: `before-chronicle.jpg` → `after-mobile-chronicle.jpg`.

### E. Kaczka (easter egg)
Pięć szybkich kliknięć w naszywkę PATO: kaczka robi beczkę, a pasek komunikatów podaje: *„Biuro Prasowe dementuje: kaczka nie wykonała beczki. Był to manewr orientacyjny, zaplanowany od początku.”* Nic nie jest zapisywane. Przy włączonym ograniczeniu ruchu kaczka się nie obraca, ale dementi i tak się pojawia (co jest jeszcze śmieszniejsze). Zrzut: `after-duck-denial.jpg`.

### F. Poprawka zasady płci (commit 7d17dfd)
`editorial_stories.py`: „Gratulacje nadeszły też od drugiej osoby, która latała tego samego wieczoru: {pilot}.”

### G. Fikstur do przeglądu (commit 7e1ec17)
`tools/fun_lab_fixture.py`: fikcyjna kampania (Mewa i Bocian, te same zmyślone imiona co w demo) rozegrana przez prawdziwy `Store`, z katastrofami, w folderze tymczasowym kasowanym przy wyjściu. Nie czyta żadnego prawdziwego zapisu, bazy ani sekretu. Sekrety są losowe dla każdego uruchomienia i nigdzie się nie wyświetlają; fikstur sam loguje lokalne zapytania, więc nie trzeba hasła.

### H. Misje (gałąź `experiment/pato-fun-lab-missions`, baza `caf00a0`)
Na `main` widok Misji ma już własny projekt: wybór celu, kartę zadania z mapą, pasek etapów, karty pilotów z dowodem (statek, czas, „Powtórka”), podpowiedzi z Atlasu i ostatnie wyprawy. Przeniosłem z wcześniejszego eksperymentu tylko to, czego tam brakowało, w komponentach i stylu `main`:
- **„Co na to prasa” przy zaliczonym etapie** (commit 5221d1c): ten sam przycisk co w Kronice, obok „Powtórki”, gdy redakcja napisała o tym zdarzeniu. Otwiera Gazetę na właściwym numerze. Cofnięta próba nie dostaje linku.
- **Komunikat Biura Prasowego** (commit 132c20f): kartka pod etapami, oznaczona piórem satyry ✎ jak tablica BHP. Komentuje misję, nigdy pilota: brak misji, start, część etapów, przestój po tygodniu (tylko gdy serwer podał datę startu, więc nigdy w demie statycznym) i sukces. Cel bierze z pierwszego etapu misji (Mun, Minmus, Kerbin).
- Demo przebudowane w commicie b5ebb6b.

Pominięte, bo `main` już to ma: status misji na Przeglądzie (✓/○ przy pilotach), uczciwy podpis etapów (etapy pochodzą teraz z serwera i dowodów kampanii, a nie z wczytanej strony kroniki, a misje sprzed powiązania z kampanią mają własny komunikat), paszport i pieczątki w Misjach (`main` ma już paszport agencji w panelu „Dorobek agencji” na Przeglądzie, obok tablicy BHP, więc drugi w Misjach byłby powtórką).

## 3. Odrzucone (i dlaczego)

| Pomysł | Dlaczego nie |
|---|---|
| Osobna sekcja „Hala wstydu” / „Muzeum” | Kolejna zakładka do szóstej, którą już trudno przejrzeć. Tablica BHP i paszport dają ten sam efekt w panelu, na który i tak się patrzy. |
| Biografie pilotów | Groziłyby wymyślaniem cech graczy. Zasada „brak wpisu = brak informacji” wyklucza charakterystyki, których nie ma w kronice. |
| Transmisja „TV” z prowadzącym na żywo | Duży koszt i ryzyko zalewania ekranu tekstem w trakcie lotu; Transmisja już jest najmocniejszym widokiem. |
| Rocznice („rok temu tego dnia”) | Kronika jest młoda, więc przez miesiące byłoby pusto. „Z archiwum na dziś” daje ten sam rytm już teraz. Rocznice warto dodać za rok. |
| Licznik serii odwiedzin, codzienne nagrody | Mechanika manipulacyjna, wprost wykluczona w briefie. |
| Dźwięk „kwaku” przy easter eggu | Dodatkowy plik i niespodziewany dźwięk w biurze; dementi wystarczy. |
| Nachylenie pieczątek przez `style=""` | Polityka CSP (`style-src 'self'`) blokuje style w atrybutach; użyłem `:nth-child`. |

## 4. Testy

**Wyniki zweryfikowane**
- `python -m unittest discover -s tests`: **124 testy, OK**.
- `tests/browser.py` na świeżo zbudowanym przenośnym demo (`tools/export_demo.py`): **PASS, 96 kontroli widoków** (1920/1440/1024/390 px, oba motywy, PL/EN). Bez przepełnień i nachodzącego tekstu, zero zewnętrznych zapytań, a do tego misje, powtórka, prasa, Atlas i biurko powrotu.
- Ręcznie w przeglądarce, bez błędów w konsoli:

| Scenariusz | Źródło danych | Widoki |
|---|---|---|
| Obaj piloci offline + długa przerwa | fikstur `long` | biurko powrotu z bilansem i nagłówkiem; powtórna wizyta pokazuje numer z archiwum |
| Świeża agencja | fikstur `fresh` | tablica „licznik ruszy z pierwszym startem”, brak paszportu |
| Obaj w locie | demo | tablica „0 katastrof”, paszport Kerbin i Mun |

Do tego: Kronika → „Co na to prasa” → Gazeta otwarta na właściwym numerze, kaczka i dementi, EN + Retro, telefon 375 px.

**Ograniczenia i oceny subiektywne**
- Ocena, że coś jest „zabawniejsze”, jest moja, nie zmierzona. Zweryfikowane jest tylko to, że działa i niczego nie psuje.
- Stan „od ostatniej wizyty” przy odświeżaniu strony nadpisuje się sam. Na zrzutach z bilansem przerwy ustawiłem go więc na 12 dni wstecz w konsoli (`since = …; drawView()`), zamiast czekać 12 dni.
- Panel przeglądarki był ukryty, więc część animacji i przewijań z `requestAnimationFrame` się wstrzymywała. Link do prasy przerobiłem więc na wersję bez czekania na klatkę i sprawdziłem pozycję przewinięcia (`scrollY`). Animacji beczki nie widziałem na żywo; sprawdzona jest tylko klasa `roll` i dementi.
- Nie testowałem ultrawide powyżej 1920 px ani profili graficznych Atlasu (nie ruszałem Atlasu).
- Scenariusze „spektakularna katastrofa na żywo” i „kamień milowy na żywo” wymagałyby kolektora; pokrywa je tylko fikstur z gotową historią.
- Nie przebudowałem `docs/index.html` (demo na GitHub Pages). To osobny krok wydania, do decyzji właściciela.

## 5. Ranking (5 = najlepiej; przy złożoności i utrzymaniu 5 = najtaniej)

| Zmiana | Rozrywka | Oryginalność | Immersja | Wizualnie | Złożoność | Utrzymanie |
|---|---|---|---|---|---|---|
| Biurko powrotu (bilans, nagłówek, archiwum dnia) | 5 | 3 | 4 | 4 | 4 | 4 |
| Tablica BHP | 5 | 5 | 5 | 5 | 5 | 5 |
| Paszport agencji (+ poprawka faktów) | 4 | 4 | 5 | 4 | 5 | 5 |
| Kronika ↔ Gazeta | 3 | 2 | 4 | 2 | 5 | 5 |
| Kaczka i dementi | 3 | 4 | 3 | 3 | 5 | 5 |
| Poprawka płci | n.d. (zgodność z zasadą) | | | | 5 | 5 |

## 6. Trzy najmocniejsze własne pomysły
1. **Tablica BHP „dni bez katastrofy”**: fakt z kroniki ubrany w rekwizyt, który wyśmiewa i porażki, i przerwy w graniu. Działa bez lotu, z lotem i po roku.
2. **Paszport z „wizytą nieplanowaną”**: atlas zdobyczy agencji, w którym katastrofa też jest pieczątką.
3. **„Z archiwum na dziś”**: jedna stara okładka dziennie dla widza, który przychodzi, gdy nikt nie gra. Spokojny powód do powrotu, bez presji.

## 7. Dalsze pomysły (nie robione)
- **Dział BHP w gazecie:** kiedy tablica się zeruje, Kerbin Times dostaje stały wątek „protokół BHP” (pasuje do mechaniki wątków z `editorial_stories.py`).
- **Paszport w Atlasie:** pieczątka na ciele w widoku systemu; kliknięcie otwiera pierwszą wizytę w Kronice.
- **Misje jako plakat misji:** naszywka z kaczką i celem, „karty pokładowe” pilotów, a po zaliczeniu link do numeru gazety. Dziś to najbiedniejszy widok.
- **Rekordy rywalizacji z kroniki:** „najdłuższa seria bez katastrofy” per pilot, licząc wyłącznie z faktów.
- **Rocznice** po roku istnienia kroniki.
- Mniejsze rzeczy:
  - na telefonie biurko powrotu zabiera cały pierwszy ekran; można by je zwijać po pierwszym obejrzeniu;
  - usunąć dublowanie „Ostatnich wydarzeń” w czasie przerwy;
  - zamienić „Mewa …, Bocian …” na czytelny status.

## 8. Zalecany kierunek
PATO nie potrzebuje więcej sekcji, tylko **więcej życia w chwilach, gdy nikt nie gra**, bo to większość odwiedzin. Kierunek: każdy fakt z kroniki dostaje **rekwizyt ze świata agencji** (tablica, paszport, pieczątka, okładka), a satyrę zawsze pisze redakcja i jest wyraźnie oznaczona. Fakty zostają twarde, humor dopisuje świat wokół nich. Nowe pomysły najpierw jako ulepszenie istniejącego panelu, dopiero potem jako nowy widok.

## 9. Jak to obejrzeć lokalnie

Python z venv (systemowy nie ma fastapi):
```
cd outputs/pato-fun-lab
VENV=../../work/venv/Scripts/python.exe
$VENV tools/fun_lab_fixture.py --scenario long  --port 8812   # przerwa, katastrofy
$VENV tools/fun_lab_fixture.py --scenario fresh --port 8813   # świeża agencja
$VENV run.py --demo --port 8811                               # wbudowane demo, obaj w locie
```
- Otwórz `http://127.0.0.1:8812/`. Żeby zobaczyć bilans przerwy przy powtórnej wizycie, wpisz w konsoli przeglądarki: `since = Date.now() - 12*86400000; drawView()`.
- Kaczka: kliknij 5 razy szybko w naszywkę PATO w lewym górnym rogu.

Testy:
```
$VENV -m unittest discover -s tests
$VENV tools/export_demo.py /tmp/demo.html && $VENV tests/browser.py /tmp/demo.html
```
Zrzuty przed i po: `guides/fun-lab/`. Wszystkie dane na nich są fikcyjne.
