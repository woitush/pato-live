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

# The same editions in English, entry for entry, so a reader can switch language.
EDITIONS_EN = {
    "launch": (
        (
            (
                "Launch pad ready for reuse. Plot now vacant",
                "We are pleased to announce that the best-connected plot on the spaceport is free again. A moment ago {ship} stood on it. Now the chronicle has recorded the vessel's switch into flight. The agency photographer would happily show the empty concrete. At last the whole success fits in one frame.",
                "For the column “what to pack for your next trip”, the editors recommend a spare pencil. At the first countdown everyone has one. By the second, all of them are in the pocket of the person who stepped outside the hangar to watch the launch.",
            ),
            (
                "Best view went to the guy who popped out for coffee",
                "Our newsroom uses a simple method for predicting launches. You sit at your desk, stare at the pad for an hour, then turn to the kettle for one minute. In that brief window {ship} would certainly have looked its finest.",
                "Fortunately the altimeter does not drink coffee. It left in the black box the moment the vessel began to climb. Readers are advised to drag the recording back to the very start. It is the only replay in our schedule during which you can safely put the kettle on.",
            ),
        ),
        (
            (
                "Spaceport shortens its queue by one vessel",
                "A launch is a fine moment for those who stay on the ground, too. For a short while the office windows show the whole sky, and one magnet can finally be moved on the departures board. This one would read “{ship}”. Please keep it. Magnets, unlike rockets, are ordered only once a quarter.",
                "For the commemorative album we are filing the record of the switch into flight. It has one great advantage over the staff group photo. Nobody has to walk back from the car park because they happened to blink.",
            ),
            (
                "Cheapest part of the rocket stayed behind. The shadow",
                "For a spectator by the fence, a launch begins when you have to tilt your head back. For the chronicle the moment was marked by a change of phase and a rise in altitude. Both methods work splendidly, though only the first sometimes ends with a visit to a masseur.",
                "We followed the entry for “{ship}” from a comfortable armchair. In the next issue we will consider a supplement for the field audience: a folding chin rest. The subscriptions desk would prefer a postcard. The chin rest does not fit in their envelopes.",
            ),
        ),
    ),
    "orbit": (
        (
            (
                "One stop is enough on this timetable",
                "The orbital connections office presents the most economical timetable in agency history. The “from” and “to” columns can hold the same planet. The vessel “{ship}” already has a confirmed orbit insertion in the chronicle. It remains to decide which side to hang the timetable on, so it can be read from above.",
                "On the souvenir postcard we suggest leaving room for two signatures. One for the person who spots the vessel. The other for the same person, once they start telling everyone they saw it earlier.",
            ),
            (
                "Kerbin gets a ring road. Where is the exit?",
                "We tried to mark the route of “{ship}” on the newsroom map. The pencil came back to where it started, so the intern began to rub the drawing out. We had to explain that in the space section a circle is sometimes the complete illustration of a story.",
                "The flight log holds two consecutive samples in the orbital phase with the periapsis above the agreed threshold. That is enough for the chronicle. A reader's question about the nearest petrol station will be answered once cartography gets its eraser back.",
            ),
        ),
        (
            (
                "Travel agency recommends a room with a moving view",
                "An ordinary hotel charges for a view of one side of the world. In orbit the same porthole can do far more. So in our brochure “{ship}” would get a two-page spread, with one small window on it and a very long list of possible views.",
                "Telemetry signed off the orbit. Getting the brochure past the printer is harder. The editors are still trying to fold into an envelope a photo that the designer accidentally laid out at planetary scale.",
            ),
            (
                "Orbital post seeks postman with a good sense of timing",
                "The address on the envelope looks simple: “{ship}”, above Kerbin. The trouble starts with where exactly the postman should stand. Trusting a paper map, he could wait a very long time with the delivery slip at a spot the vessel has just passed.",
                "The chronicle did better than the post. It kept the game time of the orbit insertion, so even after the session the right moment can be found. We are keeping the envelope at the newsroom. The stamp was nice.",
            ),
        ),
    ),
    "landing": (
        (
            (
                "Cartography may finally put down a full stop",
                "A flight line has the drawback of always needing to be extended. Today the cartographer finally got a breather. For “{ship}” the chronicle recorded the switch from flight to landed. On our paper map we can put a dot right here and close the inkwell.",
                "For the ceremonial stamp we would order the words “on site”. It is short, fits even on a small postcard and spares the spokesperson the question of when the return is planned.",
            ),
            (
                "Ground accepts vessel. No review posted yet",
                "When a plane lands, someone in the last row usually starts clapping. For “{ship}” the editors settle for two consecutive readings confirming surface contact. Telemetry has one edge over applause: you can rewind it.",
                "We are leaving one column blank. A phase change alone cannot tell how soft the touchdown was. We could ask the ground for its impressions, but our interviews desk has had a rock on hold since last Thursday.",
            ),
        ),
        (
            (
                "Ground service counter gains a customer",
                "At the agency's orbital branch even passing a form through the window would take calculations. After “{ship}” landed, things are simpler. The chronicle already shows it on the surface. Our cartoonist immediately drew a ticket window next to it.",
                "Asked who would serve the first ticket, he pointed at an empty stool. It is the most realistic detail of the drawing. In every office the agency knows, someone has just gone out for a new pad of tickets.",
            ),
            (
                "After the flight you can lose your keys under the vessel again",
                "Some small pleasures return only on the surface. You can trace a landing leg in the dust, or spend half a day looking for a nut in its shadow. “{ship}” has appeared in the chronicle as landed, so the classifieds desk is rubbing its hands.",
                "For now we will print only the confirmation of the phase. Lost-nut notices are welcome for the next issue, provided someone actually loses one and is ready to describe its exact shade of grey.",
            ),
        ),
    ),
    "splashdown": (
        (
            (
                "Space programme gets a coastline of its own",
                "In the agency catalogue a small wave can be drawn next to “{ship}” today. After the flight phase came further splashdown readings. The official desk proposes marking the moment with a maritime edition of the bulletin, ideally printed on something that keeps at least its title when wet.",
                "The cover design has already caused the first turf war. The space desk wants stars at the top, the maritime desk wants a fish at the bottom. The designer suggests a duck. It reconciles water with flight and looks exceptionally good on our crest.",
            ),
            (
                "Towel promoted to space equipment department",
                "Until now our rescue equipment pages were filled with dramatic parachute drawings. After the splashdown entry for “{ship}”, the illustrator brought in a drawing of a towel. It is checked, takes half a column and is the only item in the issue with a washing label.",
                "We record the water and the end of the flight phase. Recovering the vessel is another story and would need its own confirmation. For editorial purposes it is enough to have rescued the drawing. Someone put a wet mug on it.",
            ),
        ),
        (
            (
                "The fleet has its bathing edition today",
                "The press office would be casting for the right postcard right now. “{ship}” has a confirmed splashdown in the log, so the winter view of the hangar is out. The editors' favourite is a small duck on a big sea, with a sky wide enough to show where it came back from.",
                "On the back of the postcard we would print the game time. Years later it will open the right page of the chronicle. Other souvenirs tend to reveal much less, especially the ones that say “greetings from the seaside”.",
            ),
            (
                "Harbour desk takes over the aviation column",
                "The aviation editor left a note about “{ship}” on the desk and went for another sheet of paper. Had he come back to our comic-strip newsroom, a man in a captain's cap would already be sitting at his desk. That is how fast a specialism changes after a splashdown.",
                "In the chronicle the line is very precise. First comes flight, then two matching readings of being in the water. Between them lies the whole dispute over who gets the byline. We decided to give the cap to the duck.",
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
    pick = int.from_bytes(digest, "big") % len(variants)
    edition, english = variants[pick], EDITIONS_EN[event["type"]][pick]
    name = event.get("vessel_name")
    ship = name or "pojazd z dziennika lotów"
    ship_en = name or "a vessel from the flight log"
    return [
        dict(
            event_id=event["id"],
            editorial_voice=voice,
            facts=facts,
            satire=headline,
            paragraphs=[p.format(ship=ship) for p in (lead, body)],
            en=dict(
                satire=other[0],
                paragraphs=[p.format(ship=ship_en) for p in other[1:]],
            ),
            status="template",
        )
        for voice, (headline, lead, body), other in zip(
            ("PATO Official", "The Kerbin Times"), edition, english
        )
    ]
