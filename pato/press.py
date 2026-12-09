"""Paired satirical columns. The factual dispatch stays separate in the reader."""

from hashlib import blake2b


# Each entry is one edition: two editors writing about the same event.
EDITIONS = {
    "launch": (
        (
            (
                "Wyrzutnia do ponownego użytku. Miejsce już wolne",
                "Z przyjemnością ogłaszamy zwolnienie najlepiej skomunikowanej działki na kosmodromie. Jeszcze przed chwilą stał na niej {ship}. Teraz, kronika zarejestrowała przejście pojazdu w lot. Fotograf agencji najchętniej pokazałby pusty beton. Wreszcie cały sukces mieści się w kadrze.",
                "W rubryce „co zabrać w następną podróż” redakcja proponuje zapasowy ołówek. Przy pierwszym odliczaniu każdy ma swój. Przy drugim wszystkie są już w kieszeni człowieka, który wyszedł przed hangar zobaczyć start.",
            ),
            (
                "Najlepszy widok miał gość, który wyszedł po kawę",
                "W naszej redakcji obowiązuje prosty sposób przewidywania startów. Trzeba usiąść przy biurku, patrzeć na wyrzutnię przez godzinę, po czym na minutę odwrócić się do czajnika. W tym krótkim oknie {ship} z całą pewnością prezentowałby się najpiękniej.",
                "Na szczęście wysokościomierz nie pije kawy. Zostawił w czarnej skrzynce moment, w którym pojazd zaczął nabierać wysokości. Czytelnikom polecamy przesunąć zapis do samego początku. To jedyna powtórka w naszej ramówce, podczas której można spokojnie nastawić wodę.",
            ),
        ),
        (
            (
                "Kosmodrom skrócił kolejkę o jeden statek",
                "Start to piękna chwila także dla tych, którzy zostają na dole. Przez krótką chwilę z okien administracji widać całe niebo, a na tablicy odlotów można wreszcie przesunąć jeden magnes. Tym razem nosiłby napis „{ship}”. Prosimy go zachować. Magnesy, w odróżnieniu od rakiet, zamawiamy tylko raz na kwartał.",
                "Do pamiątkowego albumu wkładamy odczyt przejścia w lot. Ma jedną wielką zaletę nad grupową fotografią pracowników. Nikt nie musi wracać z parkingu, bo akurat zamknął oczy.",
            ),
            (
                "Na dole został najtańszy element rakiety. Cień",
                "Dla widza pod ogrodzeniem start zaczyna się wtedy, kiedy trzeba zadrzeć głowę. Dla kroniki chwilę tę wyznaczyły zmiana fazy i wzrost wysokości. Oba sposoby sprawdzają się znakomicie, choć tylko pierwszy kończy się czasem wizytą u masażysty.",
                "Śledziliśmy wpis o statku „{ship}” z wygodnego fotela. W następnym numerze rozważymy dodatek dla publiczności terenowej: rozkładaną podpórkę pod brodę. Dział prenumeraty wolałby pocztówkę. Podpórka nie mieści mu się w kopercie.",
            ),
        ),
    ),
    "orbit": (
        (
            (
                "Na rozkładzie jazdy wystarczy jeden przystanek",
                "Biuro połączeń orbitalnych przedstawia najoszczędniejszą tablicę w historii agencji. W rubrykach „skąd” i „dokąd” można umieścić tę samą planetę. Statek „{ship}” ma już w kronice potwierdzone wejście na orbitę. Pozostaje ustalić, z której strony powiesić rozkład, żeby dało się go przeczytać z góry.",
                "Na pamiątkowej pocztówce proponujemy zostawić miejsce na dwa podpisy. Jeden dla osoby, która wypatrzy statek. Drugi dla tej samej osoby, kiedy zacznie opowiadać, że widziała go już wcześniej.",
            ),
            (
                "Kerbin ma obwodnicę. Gdzie jest zjazd?",
                "Na redakcyjnej mapie próbowaliśmy zaznaczyć trasę statku „{ship}”. Ołówek wrócił do punktu wyjścia, więc praktykant zaczął ścierać rysunek. Musieliśmy mu wyjaśnić, że akurat w dziale kosmicznym kółko bywa kompletną ilustracją artykułu.",
                "W zapisie lotu są dwie kolejne próbki z fazą orbitalną i peryapsydą ponad przyjętym progiem. To wystarcza do kroniki. Na pytanie czytelnika o najbliższą stację benzynową odpowiemy, kiedy dział kartografii odzyska gumkę.",
            ),
        ),
        (
            (
                "Biuro podróży poleca pokój z ruchomym widokiem",
                "Zwykły hotel wystawia rachunek za widok na jedną stronę świata. Przy orbicie ten sam iluminator ma znacznie większe możliwości. Dlatego w naszym folderze reklamowym statek „{ship}” dostałby rozkładówkę, a na niej jedno małe okno i bardzo długą listę potencjalnych widoków.",
                "Odbiór orbity poświadczyła telemetria. Odbiór folderu przez drukarnię jest sprawą trudniejszą. Redakcja wciąż próbuje złożyć do koperty zdjęcie, które grafik przez pomyłkę zaprojektował w skali planety.",
            ),
            (
                "Poczta orbitalna szuka listonosza z dobrym wyczuciem chwili",
                "Adres na kopercie wydaje się prosty: „{ship}”, nad Kerbinem. Kłopot zaczyna się przy pytaniu, gdzie dokładnie ma stanąć doręczyciel. Gdyby zaufał papierowej mapie, mógłby bardzo długo czekać z awizem w miejscu, które statek właśnie minął.",
                "Kronika poradziła sobie lepiej od poczty. Przy zapisie wejścia na orbitę zostawiła czas gry. Dzięki temu nawet po sesji da się odnaleźć właściwy moment. Kopertę zostawiamy w redakcji. Znaczek był ładny.",
            ),
        ),
    ),
    "landing": (
        (
            (
                "Dział kartografii może już postawić kropkę",
                "Linia lotu ma tę wadę, że ciągle trzeba ją przedłużać. Dzisiaj kartograf dostał wreszcie chwilę wytchnienia. Dla statku „{ship}” kronika zapisała przejście z lotu do stanu lądowania. Na naszej papierowej mapie można w tym miejscu postawić kropkę i zamknąć kałamarz.",
                "Na uroczystą pieczątkę zamówilibyśmy napis „na miejscu”. Jest krótki, mieści się nawet na małej pocztówce i nie wymaga od rzecznika odpowiedzi na pytanie, kiedy planowany jest powrót.",
            ),
            (
                "Grunt przyjął statek. Recenzji na razie nie wystawił",
                "Kiedy samolot ląduje, ktoś w ostatnim rzędzie zwykle zaczyna klaskać. W przypadku statku „{ship}” redakcja poprzestaje na dwóch kolejnych odczytach potwierdzających kontakt z powierzchnią. Telemetria ma tę przewagę nad oklaskami, że da się ją przewinąć.",
                "Jedną rubrykę zostawiamy pustą. Z samej zmiany fazy nie da się ocenić miękkości przyziemienia. Moglibyśmy zapytać grunt o wrażenia, ale nasz dział wywiadów ma już jedną skałę na linii od zeszłego czwartku.",
            ),
        ),
        (
            (
                "Punkt obsługi naziemnej zyskał klienta",
                "W orbitalnym oddziale agencji nawet podanie formularza przez okienko wymagałoby obliczeń. Po lądowaniu statku „{ship}” sprawa robi się prostsza. W kronice widnieje już stan na powierzchni. Nasz rysownik natychmiast dorysował obok okienko z numerkami.",
                "Pytany, kto obsłuży pierwszy numerek, wskazał na pusty stołek. To najbardziej realistyczny szczegół tej ilustracji. W każdym znanym agencji urzędzie ktoś właśnie wyszedł po nowy bloczek.",
            ),
            (
                "Po locie znów można zgubić klucze pod pojazdem",
                "Są drobne przyjemności, które wracają dopiero na powierzchni. Można narysować obrys podpory w pyle albo przez pół dnia szukać nakrętki w jej cieniu. Statek „{ship}” pojawił się w kronice jako wylądowany, więc dział ogłoszeń już zaciera ręce.",
                "Na razie wydrukujemy jedynie potwierdzenie fazy. Ogłoszenia o zgubionych nakrętkach chętnie przyjmiemy do następnego numeru, o ile ktoś rzeczywiście taką zgubi i będzie gotów bardzo dokładnie opisać odcień szarości.",
            ),
        ),
    ),
    "splashdown": (
        (
            (
                "Program kosmiczny dostał własną linię brzegową",
                "W katalogu agencji przy statku „{ship}” można dziś narysować małą falę. Po fazie lotu pojawiły się kolejne odczyty wodowania. Redakcja oficjalna proponuje uczcić ten moment morskim wydaniem biuletynu, najlepiej wydrukowanym na czymś, co po zamoczeniu zachowuje przynajmniej tytuł.",
                "Przy projekcie okładki pojawił się już pierwszy spór kompetencyjny. Dział kosmiczny chce umieścić na górze gwiazdy, a morski chce u dołu rybę. Grafik proponuje kaczkę. Potrafi pogodzić wodę z lotem i wyjątkowo dobrze wygląda w naszym herbie.",
            ),
            (
                "Ręcznik awansował do działu wyposażenia kosmicznego",
                "Dotychczas miejsce poświęcone wyposażeniu ratunkowemu zajmowały w naszej gazecie efektowne rysunki spadochronów. Po wpisie o wodowaniu statku „{ship}” ilustrator przyniósł rysunek ręcznika. Jest w kratę, zajmuje pół kolumny i jako jedyny przedmiot w numerze ma metkę z instrukcją prania.",
                "Odnotowujemy wodę i koniec fazy lotu. Odbiór pojazdu to osobna historia, do której potrzebowalibyśmy osobnego potwierdzenia. Na potrzeby redakcyjne wystarczy nam na razie uratowanie rysunku. Ktoś postawił na nim mokry kubek.",
            ),
        ),
        (
            (
                "Flota ma dziś wydanie kąpielowe",
                "W biurze prasowym trwałby właśnie casting na odpowiednią pocztówkę. Statek „{ship}” ma w dzienniku potwierdzone wodowanie, więc zimowy widok hangaru odpada. Faworytem redakcji jest niewielka kaczka na dużej wodzie, z niebem dostatecznie obszernym, żeby było wiadomo, skąd wróciła.",
                "Na odwrocie pocztówki wydrukowalibyśmy czas gry. Po latach pozwoli otworzyć właściwą stronę kroniki. Inne pamiątki mają zwyczaj zdradzać znacznie mniej, zwłaszcza te z napisem „pozdrowienia znad wody”.",
            ),
            (
                "Dział portowy przejmuje rubrykę lotniczą",
                "Redaktor lotniczy zostawił na biurku notatkę o statku „{ship}” i poszedł po kolejny arkusz papieru. Gdyby wrócił do naszej komiksowej redakcji, przy jego biurku siedziałby już człowiek w kapitańskiej czapce. Tak szybko w gazecie zmienia się specjalizacja po wodowaniu.",
                "W kronice granica przebiega bardzo konkretnie. Najpierw jest lot, potem dwa zgodne odczyty stanu na wodzie. Między nimi mieści się cały spór o to, kto dostanie podpis pod artykułem. Postanowiliśmy dać czapkę kaczce.",
            ),
        ),
    ),
}


def articles(event):
    facts = {
        key: event.get(key)
        for key in (
            "id",
            "type",
            "player_id",
            "vessel_name",
            "body",
            "real_timestamp",
            "game_ut",
            "alt_m",
        )
    }
    variants = EDITIONS.get(event["type"])
    if not variants:
        # A stage separation is a chronicle entry. Neither paper prints an edition.
        return []
    digest = blake2b(event["id"].encode(), digest_size=2).digest()
    edition = variants[int.from_bytes(digest, "big") % len(variants)]
    ship = event.get("vessel_name") or "pojazd z dziennika lotów"
    return [
        dict(
            event_id=event["id"],
            editorial_voice=voice,
            facts=facts,
            satire=headline,
            paragraphs=[p.format(ship=ship) for p in (lead, body)],
            status="template",
        )
        for voice, (headline, lead, body) in zip(
            ("PATO Official", "The Kerbin Times"), edition
        )
    ]
