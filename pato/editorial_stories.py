"""The stories. Each step is a list of wordings of the same beat.

Facts come only from placeholders filled from the chronicle. A wording that
starts with "?a,b|" needs those facts without printing them. Players never
speak; every quote belongs to a fictional institution. Polish names stay in
the nominative ("Za sterami: {pilot}", "na nazwisko {pilot}"), because the
pilots choose their own names and the paper cannot decline them.
"""

# Titles of running stories, shown with links to their earlier episodes.
SERIES = {
    "crash_desk": {"pl": "Z akt Komisji Lotów", "en": "From the Flight Inquiry files"},
    "insurance": {"pl": "Afera ubezpieczeniowa · {pilot}", "en": "The insurance affair · {pilot}"},
    "registry": {"pl": "Rejestr nazw · „{ship}”", "en": "The name registry · {ship}"},
    "race": {"pl": "Wyścig do światów", "en": "The race for worlds"},
    "colony": {"pl": "Biuro Dobrowolnej Kolonizacji · „{colony_ship}”", "en": "The Voluntary Colonisation Office · {colony_ship}"},
    "mun": {"pl": "Pierwsza wyprawa na Mun · {pilot}", "en": "First expedition to the Mun · {pilot}"},
}

# ---------------------------------------------------------------- insurance

_OFFICIAL_PARTS = [
    {  # part I: the agency sees no story
        "pl": [
            ["Agencja: lądowanie zakończone pełnym kontaktem z gruntem"],
            ["Statek „{ship}” wylądował na {body_loc}. Pomiar prędkości przyziemienia: {touchdown} m/s. Za sterami: {pilot}."],
            ["Biuro Prasowe PATO zapoznało się z doniesieniami Kerbin Times o zainteresowaniu ubezpieczyciela i uznaje je za przedwczesne. Ubezpieczyciel, jak przypomina biuro, interesuje się wszystkim, co spada, łącznie z kursem walut."],
            ["Dyrekcja poleciła sporządzić notatkę wyjaśniającą. Notatka liczy trzy zdania. Pierwsze stwierdza, że statek wylądował. Drugie, że wylądował na pewno. Trzecie usunięto na prośbę Działu Prawnego, który uznał je za zbyt szczere."],
            ["Agencja dziękuje pilotowi i zapewnia, że grunt nie zgłaszał zastrzeżeń. Nie pytaliśmy go, ale milczenie traktujemy jako zgodę."],
        ],
        "en": [
            ["Agency: landing completed with full ground contact"],
            ["{ship} has landed on {the_body} at a measured {touchdown} m/s, flown by {pilot}."],
            ["The PATO Press Office has read The Kerbin Times's report of the insurer's interest and considers it premature. The insurer, the office reminds us, takes an interest in everything that falls, including the exchange rate."],
            ["The board has ordered an explanatory note. It is three sentences long. The first says the vessel landed. The second says it definitely landed. The third was removed at the request of Legal, which found it too honest."],
            ["The agency thanks the pilot and confirms that the ground has raised no objections. We did not ask it, but we take silence as consent."],
        ],
    },
    {  # part II: the agency answers the clause
        "pl": [
            ["Biuro Prasowe o klauzuli ósmej: agencja nie jest klientem, tylko partnerem"],
            ["Statek „{ship}” wylądował na {body_loc}. Pomiar prędkości przyziemienia: {touchdown} m/s. Za sterami: {pilot}. Kerbin Times opisuje to lądowanie jako część {part_roman} swojej afery ubezpieczeniowej."],
            ["Agencja przeczytała klauzulę ósmą trzy razy i uznała, że jej nie dotyczy. Agencja nie jest bowiem klientem ubezpieczyciela, tylko jego partnerem strategicznym. Ubezpieczyciel potwierdził partnerstwo i przysłał cennik partnerski. Jest wyższy od zwykłego o koszt partnerstwa."],
            ["Dział Prawny przygotowuje odpowiedź. Na razie składa się ona z tytułu „Odpowiedź” i przypisu, że treść zostanie uzupełniona po trzecim przykładzie, o którym tak chętnie pisze Kerbin Times."],
            ["Agencja gratuluje pilotowi kolejnego lotu i prosi czytelników, by o lądowaniach czytali w naszym biuletynie. Jest krótszy i ma więcej zdjęć."],
        ],
        "en": [
            ["Press Office on clause 8: the agency is not a customer but a partner"],
            ["{ship} has landed on {the_body} at a measured {touchdown} m/s, flown by {pilot}. The Kerbin Times calls this landing part {part_roman} of its insurance affair."],
            ["The agency read clause 8 three times and concluded that it does not apply. The agency is not the insurer's customer, it is its strategic partner. The insurer confirmed the partnership and sent its partner rates, which are higher than the ordinary rates by the cost of partnership."],
            ["Legal is preparing a response. So far it consists of the title ‘Response’ and a footnote saying the text will follow after the third example The Kerbin Times keeps mentioning."],
            ["The agency congratulates the pilot on another flight and invites readers to follow landings in our own bulletin. It is shorter and has more pictures."],
        ],
    },
    {  # part III: a subsidiary is founded
        "pl": [
            ["PATO odpowiada na część {part_roman} afery. Agencja zakłada własnego ubezpieczyciela"],
            ["Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Pomiar prędkości przyziemienia: {touchdown} m/s. Za sterami: {pilot}. Biuro Prasowe odnotowało także, że Kerbin Times opisał to lądowanie jako kolejną część swojej afery."],
            ["Agencja nie zamierza dłużej czytać o sobie w rubryce szkód. Od dziś działa PATO Assurance, spółka córka, której jedynym zadaniem jest ubezpieczanie agencji od jej dotychczasowego ubezpieczyciela. Siedziba mieści się w szafie na hali montażowej. Szafa ma własną polisę."],
            ["Kerbin Insurance Group odpowiedziała w ciągu godziny. Nową spółkę również objęła klauzulą ósmą, „na wypadek, gdyby szafa zaczęła lądować”. Biuro Prasowe uważa to za dowód, że ubezpieczyciel traktuje agencję poważnie. Kerbin Times uważa to za dowód czegoś zupełnie innego i obiecuje to opisać."],
            ["Agencja dziękuje pilotowi za lot i przypomina, że każde lądowanie kończy się na ziemi. Niektóre po prostu kończą się na niej wyraźniej."],
        ],
        "en": [
            ["PATO answers part {part_roman} of the affair by founding its own insurer"],
            ["The chronicle records {ship} landing on {the_body} at a measured {touchdown} m/s, flown by {pilot}. The Press Office notes that The Kerbin Times has filed it as another chapter of its affair."],
            ["The agency is tired of reading about itself in the claims section. As of today it owns PATO Assurance, a subsidiary whose only purpose is to insure the agency against its insurer. Its head office is a cupboard in the assembly hall. The cupboard has its own policy."],
            ["Kerbin Insurance Group replied within the hour by extending clause 8 to the subsidiary, ‘in case the cupboard starts landing’. The Press Office calls this proof that the insurer takes the agency seriously. The Times calls it proof of something else and promises to explain what."],
            ["The agency thanks the pilot for the flight and reminds readers that every landing ends on the ground. Some simply end on it more decisively."],
        ],
    },
    {  # later: the subsidiary's eventful life
        "aligned": 3,
        "pl": [
            [
                "PATO Assurance po części {part_roman} afery: spółka córka zatrudnia aktuariusza konkurencji",
                "PATO Assurance składa pierwszy wniosek o odszkodowanie. Adresatem jest Kerbin Insurance Group",
                "Część {part_roman}: PATO Assurance i Kerbin Insurance Group rozmawiają o fuzji",
            ],
            ["Statek „{ship}” wylądował na {body_loc}. Pomiar prędkości przyziemienia: {touchdown} m/s. Za sterami: {pilot}. Kerbin Times opisuje to lądowanie jako część {part_roman} swojej afery ubezpieczeniowej."],
            [
                "PATO Assurance, spółka, którą agencja powołała do obrony przed ubezpieczycielem, zatrudniła pierwszego aktuariusza. Przyszedł prosto z Kerbin Insurance Group i przyniósł ze sobą teczkę na nazwisko {pilot}. Twierdzi, że przez pomyłkę. Dział Kadr twierdzi, że to najlepsza pomyłka w historii rekrutacji.",
                "PATO Assurance złożyła pierwszy w swojej historii wniosek o odszkodowanie. Dotyczy „szkód wizerunkowych poniesionych w wyniku publikacji Kerbin Times w kolejnych częściach afery”. Wniosek skierowano do Kerbin Insurance Group, bo to jedyny ubezpieczyciel, który odbiera od agencji telefon.",
                "Zarządy PATO Assurance i Kerbin Insurance Group spotkały się w sali konferencyjnej ubezpieczyciela. PATO Assurance przyniosła swoją szafę, czyli całą siedzibę. Ubezpieczyciel zaproponował fuzję, w której szafa zachowa pełną autonomię, a cała reszta przejdzie do ubezpieczyciela.",
            ],
            [
                "Kerbin Insurance Group odpowiedziała, że teczka nie jest jej potrzebna, bo ma kopię. I kopię kopii, na wypadek gdyby pierwsza kopia twardo wylądowała.",
                "Ubezpieczyciel rozpatrzył wniosek w rekordowym czasie i odrzucił go na podstawie klauzuli ósmej. Klauzula, jak się okazało, obejmuje także wnioski o odszkodowanie za klauzulę.",
                "Biuro Prasowe nazywa rozmowy „konstruktywnymi”. Kerbin Times nazywa je „przejęciem szafy”. Szafa nie zabrała głosu, co obie strony uznały za dowód jej profesjonalizmu.",
            ],
            [
                "Agencja dziękuje pilotowi za lot. Pozostałe sprawy prowadzi spółka córka, a spółka córka, jak przypomina Dyrekcja, też jest częścią rodziny.",
                "Agencja gratuluje pilotowi powrotu na powierzchnię. Rozmowy z ubezpieczycielem potrwają dłużej niż lot, ale to, jak przypomina Dyrekcja, też jest pewna forma stabilności.",
            ],
        ],
        "en": [
            [
                "PATO Assurance after part {part_roman}: the subsidiary hires a rival's actuary",
                "PATO Assurance files its first claim. It is addressed to Kerbin Insurance Group",
                "Part {part_roman}: PATO Assurance and Kerbin Insurance Group discuss a merger",
            ],
            ["{ship} has landed on {the_body} at a measured {touchdown} m/s, flown by {pilot}. The Kerbin Times calls this landing part {part_roman} of its insurance affair."],
            [
                "PATO Assurance, the subsidiary the agency founded to defend itself against its insurer, has hired its first actuary. He came straight from Kerbin Insurance Group and brought the folder on {pilot} with him, by mistake, he says. HR calls it the best mistake in the history of recruitment.",
                "PATO Assurance has filed the first claim in its history, for ‘reputational damage caused by The Kerbin Times across successive parts of the affair’. It was sent to Kerbin Insurance Group, the only insurer that still takes the agency's calls.",
                "The boards of PATO Assurance and Kerbin Insurance Group met in the insurer's conference room. PATO Assurance brought its cupboard, which is its entire head office. The insurer proposed a merger in which the cupboard keeps full autonomy and everything else passes to the insurer.",
            ],
            [
                "Kerbin Insurance Group replied that it does not need the folder because it has a copy. And a copy of the copy, in case the first copy lands hard.",
                "The insurer handled the claim in record time and rejected it under clause 8, which, it turns out, also covers claims about clause 8.",
                "The Press Office calls the talks ‘constructive’. The Times calls them ‘a cupboard takeover’. The cupboard declined to comment, which both sides took as proof of its professionalism.",
            ],
            [
                "The agency thanks the pilot for the flight. Everything else is handled by the subsidiary, which, the board reminds us, is family too.",
                "Congratulations to the pilot on returning to the surface. Talks with the insurer will take longer than the flight did, which the board describes as a kind of stability.",
            ],
        ],
    },
]

_INSURANCE_SOFT_OFFICIAL = {
    "pl": [
        ["Lądowanie podręcznikowe. Agencja ogłasza dzień spokojnej powierzchni"],
        ["Statek „{ship}” usiadł na {body_loc} z prędkością {touchdown} m/s według pomiaru. Za sterami: {pilot}. Biuro Prasowe przypomina, że to ten sam pilot, którego lądowania Kerbin Times opisywał dotąd w rubryce szkód ({prev_list})."],
        ["Dyrekcja zarządziła, by protokół z tego lądowania oprawić i powiesić w sali ubezpieczyciela, naprzeciwko jego ulubionego wykresu. Przewiduje, że wykres będzie się czuł nieswojo."],
        ["PATO Assurance, spółka powołana do obrony agencji przed ubezpieczycielem, ogłosiła pierwszy w historii kwartał bez pracy. Zarząd spółki uczcił to krótkim spotkaniem w szafie, w której spółka ma siedzibę."],
        ["Agencja dziękuje pilotowi. Nie mówimy, że tak będzie już zawsze. Mówimy tylko, że dziś grunt nie ma nic do zgłoszenia."],
    ],
    "en": [
        ["A textbook landing. The agency declares a day of calm surfaces"],
        ["{ship} touched down on {the_body} at a measured {touchdown} m/s, flown by {pilot}, the same pilot whose landings The Kerbin Times had until now filed under claims ({prev_list})."],
        ["The board has ordered the report of this landing framed and hung in the insurer's meeting room, opposite its favourite chart. It expects the chart to feel uncomfortable."],
        ["PATO Assurance, founded to defend the agency from its insurer, reports its first quarter without any work. Its board celebrated briefly in the cupboard that serves as its head office."],
        ["Our thanks to the pilot. We are not saying it will always be like this. We are saying that today the ground has nothing to report."],
    ],
}

STORIES = {
    "crash_terrain": {
        "tier": "feature", "topics": ["crash", "terrain"], "institutions": [],
        "official": {
            "pl": [
                ["„{ship}” zalicza bezpośredni kontakt z {body_ins}"],
                ["Gra zarejestrowała uderzenie statku „{ship}” w teren. Kronika potwierdziła utratę pojazdu. Za sterami: {pilot}."],
                ["Zarząd nazwał to rekonesansem geologicznym. Dział Nauki poprosił, żeby następnym razem przywieźć kamień bez rakiety w środku."],
            ],
            "en": [
                ["{ship} makes direct contact with {the_body}"],
                ["The game recorded {ship} hitting terrain. The chronicle confirmed the loss. At the controls: {pilot}."],
                ["The board called it a geological survey. Science asked that next time the rock come back without a rocket embedded in it."],
            ],
        },
        "times": {
            "pl": [
                ["Komisja pyta o lądowanie „{ship}”. Geolodzy proszą o wyłączenie ich ze sprawy"],
                ["Kronika zapisała utratę statku „{ship}” na {body_loc}. Redakcja zgłosiła kandydaturę do tytułu „Geolog uderzeniowy”. Kapituła przypomina, że to nagłówek gazety, a nie odznaka."],
                ["Redakcja domaga się dymisji zarządu. Zarząd prosi o wskazanie stanowiska, z którego miałby zejść. Po dzisiejszym locie słowo „zejść” wykreślono z protokołu."],
            ],
            "en": [
                ["Inquiry opens into {ship}. Geologists ask to be left out of it"],
                ["The chronicle records the loss of {ship} on {the_body}. The paper nominated it for ‘Impact Geologist’. The committee says that is a headline, not an actual badge."],
                ["The paper demands the board step down. The board asks exactly where from. After today's flight, the words ‘step down’ were struck from the minutes."],
            ],
        },
    },
    "crash_inquiry": {
        "tier": "feature", "topics": ["crash", "investigation"], "institutions": [],
        "official": {
            "pl": [
                ["PATO otwiera śledztwo po utracie „{ship}”"],
                ["Zapis potwierdza utratę statku „{ship}”. Za sterami: {pilot}."],
                ["Na razie zarząd oferuje komisji pełną współpracę. Komisja prosi, żeby nie zaczynać od wniosków. Zarząd cofa ofertę."],
            ],
            "en": [
                ["PATO opens an inquiry after losing {ship}"],
                ["The loss of {ship} is confirmed. At the controls: {pilot}."],
                ["The board offered the committee its full cooperation. The committee asked to begin without conclusions. The board withdrew the offer."],
            ],
        },
        "times": {
            "pl": [
                ["Co stało się z „{ship}”? Redakcja czeka na dane. Zarząd już wie, że to sukces"],
                ["W Kronice jest strata pojazdu na {body_loc}. Komunikat zarządu wszedł do działu sukcesów, zanim komisja usiadła do stołu."],
                ["Redakcja miała wpisać w rubryce „przyczyna” nazwisko. Wpisała kreskę. To pierwsza rzecz w tej sprawie, którą zarząd chciałby zacytować bez poprawek."],
            ],
            "en": [
                ["What happened to {ship}? The paper wants evidence. The board already has a success"],
                ["The chronicle records a vehicle loss on {the_body}. The board filed its statement under successes before the inquiry sat down."],
                ["The paper was asked to put a name in the cause field. It put a dash. It is the first thing in the file the board wants to quote unedited."],
            ],
        },
    },
    "crash_insurer": {
        "tier": "feature", "topics": ["crash", "insurance"], "institutions": [],
        "official": {
            "pl": [
                ["Po utracie „{ship}” PATO szuka jednej polisy na całą agencję"],
                ["Kronika odnotowała kolejną utratę pojazdu. Tym razem chodzi o „{ship}”, za sterami: {pilot}."],
                ["Dział Zakupów zapytał o zniżkę flotową. Ubezpieczyciel odpowiedział, że przy tej flocie może zaoferować wyłącznie rabat na druk wniosków."],
            ],
            "en": [
                ["After losing {ship}, PATO asks for one policy to cover the fleet"],
                ["The chronicle records another vehicle loss, this time {ship}, flown by {pilot}."],
                ["Procurement asked about a fleet discount. The insurer offered a bulk discount on claim forms."],
            ],
        },
        "times": {
            "pl": [
                ["Kerbin Insurance rekrutuje po utracie „{ship}”"],
                ["O poprzedniej stracie pisaliśmy w wydaniu {last_ref}. Kronika dopisała „{ship}” i rynek pracy zareagował szybciej niż zarząd PATO."],
                ["Na pytanie, czy potrzebne jest doświadczenie w rakietach, kadry odpowiadają: wystarczy umieć rozpoznać, kiedy jedna się kończy."],
            ],
            "en": [
                ["Kerbin Insurance is hiring after the loss of {ship}"],
                ["We covered the previous loss in issue {last_ref}. The chronicle added {ship}. The job market moved before the PATO board did."],
                ["Asked whether applicants need experience with rockets, HR said it is enough to recognise when one is over."],
            ],
        },
        "ad": {
            "times": {
                "pl": ("Kerbin Insurance Group — zatrudnimy likwidatora szkód",
                       "Stabilne zatrudnienie i nieograniczone nadgodziny. Mile widziana znajomość mechaniki orbitalnej. W PATO podobno też."),
                "en": ("Kerbin Insurance Group — claims adjuster wanted",
                       "Steady employment and unlimited overtime. Orbital mechanics preferred. Apparently at PATO too."),
            },
        },
        "ad_topics": ["insurance"],
    },
    "crash_next_version": {
        "tier": "news", "topics": ["landing", "engineering"], "institutions": [],
        "official": {
            "pl": [
                ["„{ship}” zalicza kontakt z powierzchnią. PATO zamyka protokół bez aneksu"],
                ["W Kronice przy „{ship}” widnieje potwierdzony kontakt z powierzchnią. Opadanie przed kontaktem: {touchdown} m/s."],
                ["Po „{crash_ship}” dział odzysku przyjechał ze skrzynkami. Tym razem wystarczyły kluczyki."],
            ],
            "en": [
                ["{ship} reaches the surface. PATO closes the report without an appendix"],
                ["The flight of {ship} ended at the surface. Recorded descent before contact: {touchdown} m/s."],
                ["After {crash_ship}, Recovery brought crates. This time they brought the keys."],
            ],
        },
        "times": {
            "pl": [
                ["Jest „{ship}”. Numer wzrósł, liczba zgłoszeń do ubezpieczyciela stanęła"],
                ["Kronika odnotowała u „{ship}” {touchdown} m/s opadania przed kontaktem z powierzchnią. O utracie „{crash_ship}” pisaliśmy w wydaniu {last_ref}."],
                ["Redakcja zwykle mówi, że zmiana numeru to żadna reforma. Tu nowy numer przeżył spotkanie z powierzchnią. Zapisujemy poprawkę."],
            ],
            "en": [
                ["Here is {ship}. The version went up. The claim count stood still"],
                ["The chronicle records {ship} reaching the surface, descending at {touchdown} m/s before contact. We covered the loss of {crash_ship} in issue {last_ref}."],
                ["The paper usually says a new number is not a reform. This one survived the surface. We stand corrected."],
            ],
        },
    },
    "insurance_1": {
        "tier": "feature", "angle": "insurance", "topics": ["insurance", "insurer", "scandal"], "institutions": ["insurer"],
        "times": {
            "pl": [
                [
                    "Kerbin Insurance Group odnotowała. Na razie tylko odnotowała",
                    "Pierwsza teczka w dziale szkód. Ubezpieczyciel kupuje segregator na sto kartek",
                ],
                [
                    "Kronika zapisała lądowanie statku „{ship}” na {body_loc} z prędkością {touchdown} m/s według pomiaru. Za sterami: {pilot}. To {hard_n_ord_n} twarde lądowanie tego pilota w kronice i pierwsze, którym zainteresował się ubezpieczyciel.",
                ],
                [
                    "Kerbin Insurance Group zareagowała po kwadransie oświadczeniem złożonym z jednego słowa: „Odnotowaliśmy”. Zapytaliśmy, co dokładnie. Rzecznik odpowiedział, że drugie słowo jest płatne osobno, a cennik przyśle pocztą.",
                    "Ubezpieczyciel wydał oświadczenie po kwadransie. Brzmiało w całości: „Odnotowaliśmy”. Gdy poprosiliśmy o rozwinięcie, rzecznik obiecał, że rozwinięcie nastąpi, „jeśli zajdzie taka potrzeba”. Ton sugerował, że potrzebę już widzi przez okno.",
                ],
                [
                    "W siedzibie firmy założono teczkę na nazwisko {pilot}. Teczka jest na razie cienka. Dział Ryzyka zamówił jednak segregator na sto kartek i, jak słyszymy, nie zrobił tego z myślą o listach pochwalnych.",
                    "?pilot_launches_many|Aktuariusze przeliczyli wszystko, co kronika ma na nazwisko {pilot}: łącznie {pilot_launches} i jedno lądowanie, które wylądowało także na ich biurku. Nazywają to „próbą statystyczną”. W dziale szkód próbę statystyczną trzyma się już w osobnej szafce.",
                ],
                [
                    "Agencja PATO uspokaja, że prędkość przyziemienia mieściła się „w granicach możliwości konstrukcji”. Ubezpieczyciel uspokaja, że granice możliwości konstrukcji nie są przedmiotem polisy. Obie strony uspokajają się nawzajem od rana i według naszego źródła idzie im coraz gorzej.",
                ],
                [
                    "?other_recent|Na wszelki wypadek ubezpieczyciel otworzył też teczkę na nazwisko {other_pilot}, bo drugi pilot agencji też latał w ostatnich godzinach. Nie mówi, co w niej znalazł. Zamówił jednak drugi segregator.",
                ],
                [
                    "Ciąg dalszy, jak zapewnia ubezpieczyciel, „nie jest planowany”. Zachowujemy tę deklarację w archiwum na wypadek, gdyby była potrzebna.",
                    "Na pytanie, czy sprawa jest zamknięta, rzecznik odpowiedział, że jest „odnotowana”. To pierwsze słowo, którego słownik ubezpieczyciela używa w dwóch znaczeniach naraz.",
                ],
            ],
            "en": [
                [
                    "Kerbin Insurance Group has noted it. For now it has only noted it",
                    "A first folder in Claims, and a binder with room for a hundred pages",
                ],
                [
                    "The chronicle records {ship} landing on {the_body} at a measured {touchdown} m/s, flown by {pilot}. It is that pilot's {hard_n_ord} hard landing on record and the first to reach the insurer's desk.",
                ],
                [
                    "Kerbin Insurance Group issued a one-word statement fifteen minutes later: ‘Noted.’ We asked what exactly had been noted. A spokesman said a second word would be billed separately and the rates would follow by post.",
                    "The insurer's statement arrived quarter of an hour later and read, in full, ‘Noted.’ Asked to elaborate, a spokesman promised elaboration ‘should the need arise’, glancing at the window as if he could already see it coming.",
                ],
                [
                    "A folder has been opened in the name of {pilot}. It is thin for now. Risk Management has nonetheless ordered a hundred-page binder, and we understand it is not expecting fan mail.",
                    "?pilot_launches_many|Actuaries went through everything the chronicle holds on {pilot}: {pilot_launches} in total and one landing that also landed on their desk. They call it a ‘statistical sample’. Claims keeps the sample in a cupboard of its own.",
                ],
                [
                    "PATO insists the touchdown was ‘within the design envelope’. The insurer insists the design envelope is not covered by the policy. The two have been reassuring each other since morning and, a source says, it is going worse every hour.",
                ],
                [
                    "?other_recent|Just in case, the insurer has also opened a folder on the agency's other pilot, {other_pilot}, who flew in the last few hours. It will not say what is inside. It has, however, ordered a second binder.",
                ],
                [
                    "The insurer assures us no sequel is planned. We are keeping that assurance on file in case it is needed.",
                    "Asked whether the matter is closed, the spokesman said it was ‘noted’. It is the first word in the insurer's vocabulary to mean two things at once.",
                ],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_2": {
        "tier": "feature", "angle": "insurance", "topics": ["insurance", "insurer", "scandal"], "institutions": ["insurer", "fuel"],
        "times": {
            "pl": [
                [
                    "Afera ubezpieczeniowa, część {part_roman}. Ubezpieczyciel pisze klauzulę dla jednego klienta",
                    "Klauzula ósma. Kerbin Insurance Group po drugim odcinku sięga po regulamin",
                ],
                [
                    "Gdy niedawno ({prev_list}) pisaliśmy o pierwszym twardym lądowaniu w teczce na nazwisko {pilot}, ubezpieczyciel ograniczył się do słowa „Odnotowaliśmy”. Dziś kronika dopisała kolejne: statek „{ship}”, {body}, {touchdown} m/s według pomiaru.",
                ],
                [
                    "Tym razem oświadczenie miało dwa zdania i załącznik. Załącznikiem jest „klauzula ósma”, nowy punkt ogólnych warunków ubezpieczenia. Nie wymienia nikogo z nazwiska. Wymienia za to nazwę statku „{ship}”, ciało niebieskie, na którym ostatnio przyziemił, i porę, o której klient zwykle lata.",
                ],
                [
                    "– To nie jest wymierzone w nikogo personalnie – zapewnia Waldemar Składka, główny aktuariusz. – Klauzula obejmuje każdego klienta, którego teczka jest grubsza od naszego regulaminu. Na razie jest jeden taki klient, ale regulamin też dopiero rośnie.",
                ],
                [
                    "Zareagowała również Minmus Petroleum, która sprzedaje agencji paliwo. Firma wydała komunikat solidarnościowy, tyle że nie z ubezpieczycielem, tylko z własnym paliwem: twarde lądowanie dowodzi, że starczyło go na całą drogę w dół. Dział marketingu przygotowuje kampanię „Do samego końca”.",
                    "Minmus Petroleum, dostawca paliwa agencji, ogłosiła, że nie ma ze sprawą nic wspólnego. Dodała jednak, że gdyby paliwa zabrakło, lądowanie byłoby jeszcze twardsze, więc w pewnym sensie zapobiegła gorszemu. Ubezpieczyciel poprosił o to na piśmie, by móc wpisać firmę jako współsprawcę.",
                ],
                [
                    "Biuro Prasowe PATO zapowiada odpowiedź na klauzulę. Na razie odpowiedziało pytaniem, czy klauzula obejmuje także biuro prasowe. Ubezpieczyciel obiecał sprawdzić to przy trzecim przykładzie.",
                ],
            ],
            "en": [
                [
                    "The insurance affair, part {part_roman}: a clause written for one customer",
                    "Clause 8: after a second episode, Kerbin Insurance Group reaches for the rulebook",
                ],
                [
                    "When we first reported a hard landing in the folder kept on {pilot} ({prev_list}), the insurer said a single word: ‘Noted.’ Today the chronicle added another: {ship}, {the_body}, at a measured {touchdown} m/s.",
                ],
                [
                    "This time the statement had two sentences and an attachment. The attachment is clause 8, a new paragraph in the general terms. It names nobody. It does name the vessel {ship}, the body it last touched down on, and the hour at which the customer usually flies.",
                ],
                [
                    "‘It is not personal,’ says Chief Actuary Fiona Pemberton. ‘The clause applies to every customer whose folder is thicker than our terms and conditions. There is currently one such customer, but the terms are growing too.’",
                ],
                [
                    "Minmus Petroleum, which sells the agency its fuel, issued a statement of solidarity, though not with the insurer: with its fuel. A hard landing, it argues, proves the tanks lasted all the way down. Marketing is preparing a campaign called ‘To the Very End’.",
                    "Minmus Petroleum, the agency's fuel supplier, says it has nothing to do with the matter, adding that without its fuel the landing would have been harder still. The insurer has asked for that in writing so it can list the company as an accessory.",
                ],
                [
                    "The PATO Press Office has promised a response to the clause. So far it has responded with a question: does the clause also cover the Press Office? The insurer will check on the third example.",
                ],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_3": {
        "tier": "special", "angle": "insurance", "topics": ["insurance", "insurer", "scandal", "investigation"], "institutions": ["insurer"],
        "format": {"times": "investigation"},
        "times": {
            "pl": [
                [
                    "Afera ubezpieczeniowa, część {part_roman}. Kerbin Insurance Group wprowadza składkę naliczaną od grawitacji",
                ],
                [
                    "Najpierw było jedno słowo, „Odnotowaliśmy”. Potem przyszła klauzula ósma. Oba odcinki opisywaliśmy ({prev_list}). Dziś, po kolejnym twardym lądowaniu w teczce na nazwisko {pilot}, ubezpieczyciel wydał cały regulamin.",
                ],
                [
                    "Kronika potwierdza: statek „{ship}” usiadł na {body_loc} z prędkością {touchdown} m/s według pomiaru. To {hard_n_ord_n} twarde lądowanie tego pilota w kronice.",
                ],
                [
                    "Dotarliśmy do nowych Ogólnych Warunków Ubezpieczenia. Paragraf siódmy wprowadza „składkę grawitacyjną”, zależną od ciała niebieskiego. Najtaniej jest na Minmusie, „gdzie grawitacja rzadko ma coś do powiedzenia”, najdrożej na Kerbinie, „gdzie ma do powiedzenia wszystko”. Paragraf ósmy nosi tytuł „Postanowienia dotyczące jednego klienta” i nikogo nie wymienia z nazwiska. Wymienia za to nazwę statku i godziny, w których klient zwykle lata.",
                ],
                [
                    "– To nie jest wymierzone w nikogo personalnie – powtarza Waldemar Składka, główny aktuariusz. – Paragraf obejmuje każdego pilota, który nazywa się {pilot}.",
                ],
                [
                    "Dotarliśmy też do protokołu zebrania zarządu, na którym przyjęto regulamin. Zebranie trwało cztery godziny. Pierwsze trzy poświęcono ustaleniu, czy twarde lądowanie to „zdarzenie”, czy już „zwyczaj”. Głosowanie zakończyło się remisem, więc prezes wprowadził trzecią kategorię: „tradycję”. Tradycje, czytamy w protokole, objęte są wyższą stawką, bo trudniej z nich zrezygnować.",
                ],
                [
                    "Aktuariusze podkreślają, że nie oceniają całej kariery pilota. Kronika zapisała łącznie {pilot_launches} na nazwisko {pilot} i ubezpieczyciel przyznaje, że większość z nich obeszła się bez udziału działu szkód. Ta większość nie trafiła jednak do regulaminu, bo regulamin, jak tłumaczy zarząd, „nie jest od chwalenia”.",
                ],
                [
                    "Biuro Prasowe PATO, które przy poprzednim odcinku pytało, czy klauzula obejmuje także jego, dostało dziś odpowiedź. Obejmuje, ale tylko w godzinach pracy. Biuro rozważa skrócenie godzin pracy.",
                    "Minmus Petroleum, która przy poprzednim odcinku chwaliła się, że jej paliwa starczyło „do samego końca”, wycofała kampanię. Ubezpieczyciel uznał ją za przyznanie się do udziału w każdym lądowaniu, w tym w tych przyszłych.",
                ],
                [
                    "PATO rozważa zmianę ubezpieczyciela. Problem w tym, że Kerbin Insurance Group jest jedynym ubezpieczycielem na Kerbinie, który jeszcze odbiera od agencji telefon. Pozostali odbierają, ale tylko po to, żeby powiedzieć, że ich nie ma.",
                ],
                [
                    "Ciąg dalszy, jak zapewnia ubezpieczyciel, „niestety nastąpi”.",
                ],
            ],
            "en": [
                [
                    "The insurance affair, part {part_roman}: Kerbin Insurance Group introduces a premium based on gravity",
                ],
                [
                    "First there was one word, ‘Noted’. Then came clause 8. We covered both ({prev_list}). Today, after another hard landing in the folder kept on {pilot}, the insurer has published an entire rulebook.",
                ],
                [
                    "The chronicle confirms that {ship} touched down on {the_body} at a measured {touchdown} m/s. It is that pilot's {hard_n_ord} hard landing on record.",
                ],
                [
                    "We have seen the new General Terms. Section 7 introduces a ‘gravity premium’ that depends on the celestial body. Minmus is cheapest, ‘where gravity rarely has an opinion’. Kerbin is the most expensive, ‘where gravity has opinions about everything’. Section 8 is titled ‘Provisions Concerning One Customer’ and names nobody. It names the vessel instead, and the hours at which the customer tends to fly.",
                ],
                [
                    "‘It is not personal,’ Chief Actuary Fiona Pemberton repeats. ‘Section 8 applies to any pilot who happens to be called {pilot}.’",
                ],
                [
                    "We have also seen the minutes of the board meeting that adopted the rulebook. It lasted four hours. The first three were spent deciding whether a hard landing is an ‘incident’ or by now a ‘habit’. The vote was tied, so the chairman created a third category: ‘tradition’. Traditions, the minutes say, carry a higher premium because they are harder to give up.",
                ],
                [
                    "The actuaries stress that they are not judging the pilot's whole career. The chronicle holds {pilot_launches} by {pilot}, and the insurer concedes that most of them never troubled Claims. That majority did not make it into the rulebook, because a rulebook, the board explains, ‘is not for compliments’.",
                ],
                [
                    "The PATO Press Office, which asked last time whether the clause covered it too, received its answer today. It does, during office hours. The Press Office is considering shorter office hours.",
                    "Minmus Petroleum, which last time boasted that its fuel lasted ‘to the very end’, has pulled the campaign. The insurer had treated it as an admission of involvement in every landing, including future ones.",
                ],
                [
                    "PATO is considering a change of insurer. Unfortunately, Kerbin Insurance Group is the only insurer on Kerbin that still takes the agency's calls. The others answer only to say they are out.",
                ],
                [
                    "A sequel, the insurer regrets to inform us, will follow.",
                ],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_interview": {
        "tier": "special", "angle": "insurance", "topics": ["insurance", "insurer", "interview"], "institutions": ["insurer"],
        "format": {"times": "interview"},
        "times": {
            "pl": [
                ["„Nie ubezpieczamy pilotów. Ubezpieczamy grunt”. Rozmowa z głównym aktuariuszem, część {part_roman} afery"],
                ["Po kolejnym twardym lądowaniu w teczce na nazwisko {pilot} (statek „{ship}”, {body}, {touchdown} m/s według pomiaru; wcześniejsze odcinki: {prev_list}) poprosiliśmy o rozmowę Waldemara Składkę, głównego aktuariusza Kerbin Insurance Group. Przyjął nas w gabinecie wyłożonym materacami."],
                ["– Czy klauzula ósma jest wymierzona w jednego pilota?\n– Klauzula jest wymierzona w profil statystyczny. Ten profil ma przypadkiem ulubioną nazwę statku."],
                ["– Jak wycenić lądowanie, którego nie da się przewidzieć?\n– Nie wyceniamy lądowania. Wyceniamy grunt. Grunt jest bardzo przewidywalny. Zawsze jest na miejscu, nigdy się nie rusza i zawsze wygrywa."],
                ["– Czy agencja zapłaciłaby mniej, gdyby lądowała wolniej?\n– Zapłaciłaby mniej, gdyby lądowała nudno. Nasze modele mają kolumnę „nudne lądowanie”. Wciąż czekamy, aż ktoś ją wypełni."],
                ["– Czy ma pan coś do przekazania pilotowi?\n– Wyłącznie wdzięczność. Nowa struktura składek powstała z myślą o jednym kliencie i działa znakomicie. Zarząd chciałby nazwać budynek jego imieniem, ale prawnicy wciąż ustalają, czy to nie zwiększy ryzyka dla budynku."],
                ["– Co agencja może zrobić, żeby odzyskać dawną składkę?\n– Częściej lądować na Minmusie. Nasze tabele uwielbiają Minmusa. Grawitacji ma tam niewiele, a to, co ma, zatrzymuje dla siebie."],
            ],
            "en": [
                ["“We Don't Insure Pilots. We Insure the Ground.” The insurance affair, part {part_roman}"],
                ["After another hard landing in the folder kept on {pilot} ({ship}, {the_body}, a measured {touchdown} m/s; earlier episodes: {prev_list}), the Times sat down with Fiona Pemberton, Chief Actuary at Kerbin Insurance Group, in an office lined with mattresses."],
                ["Is clause 8 aimed at one pilot?\nClause 8 is aimed at a statistical profile. The profile happens to have a favourite vessel name."],
                ["How do you price a landing you can't predict?\nWe don't price the landing. We price the ground. The ground is very predictable. It is always there, it never moves, and it always wins."],
                ["Would PATO pay less if it landed slower?\nPATO would pay less if it landed boringly. Our models have a column for a boring landing. We are still waiting to fill it in."],
                ["Any message for the pilot?\nOnly gratitude. Our new premium structure was designed around a single customer and it is working beautifully. The board would like to name the building after the pilot, but Legal is still assessing the risk to the building."],
                ["Is there anything PATO can do to get its old premium back?\nLand on Minmus more often. Our tables love Minmus. It barely has any gravity, and what it has, it keeps to itself."],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_n": {
        "aligned": {"times": 3},
        "tier": "feature", "angle": "insurance", "topics": ["insurance", "insurer", "scandal"], "institutions": ["insurer"],
        "times": {
            "pl": [
                [
                    "Afera ubezpieczeniowa, część {part_roman}. Ubezpieczyciel otwiera dział jednego klienta",
                    "Część {part_roman}. Grunt składa kontrpozew",
                    "Afera ubezpieczeniowa, część {part_roman}. Kerbin Insurance Group obchodzi jubileusz współpracy",
                ],
                [
                    "Kronika zapisała kolejne twarde lądowanie w teczce na nazwisko {pilot}: statek „{ship}”, {body}, {touchdown} m/s według pomiaru. To część {part_roman} afery, którą opisujemy od wydania nr {first_ref}. Ostatnie odcinki: {prev_list}.",
                ],
                [
                    "Kerbin Insurance Group nie wydała tym razem oświadczenia. Wydała schemat organizacyjny. Pojawił się w nim nowy dział, nazwany oficjalnie „Działem Klienta Szczególnego”, a nieoficjalnie po prostu nazwiskiem z teczki. Dział ma kierownika, dwa biurka i ekspres do kawy, który według regulaminu wolno włączać tylko po lądowaniu.",
                    "Tym razem pierwszy głos zabrał grunt, a dokładniej Stowarzyszenie Właścicieli Powierzchni, organizacja, o której istnieniu nikt wcześniej nie słyszał. Stowarzyszenie złożyło kontrpozew przeciwko agencji o „wielokrotne naruszenie spokoju gruntu” i dołączyło do niego zdjęcie wgniecenia. Ubezpieczyciel uznał pozew za dobrze napisany i zatrudnił jego autora.",
                    "Ubezpieczyciel uczcił kolejny odcinek kolacją jubileuszową dla zarządu. Na stołach stały wizytówki z nazwą statku „{ship}”, a tort miał kształt krateru. Przemówienie wygłosił prezes, który podziękował „najwierniejszemu źródłu danych aktuarialnych w historii firmy”. Oklaski trwały dłużej niż lądowanie.",
                ],
                [
                    "– Nie mamy pretensji – zapewnia Waldemar Składka, główny aktuariusz. – Mamy tabelę. Tabela nie ma pretensji do nikogo. Tabela tylko rośnie.",
                    "– Każdy kolejny odcinek poprawia jakość naszych modeli – mówi Waldemar Składka, główny aktuariusz. – Jeszcze kilka i będziemy w stanie przewidzieć lądowanie, zanim pilot wsiądzie do kabiny. Zastanawiamy się, czy wtedy w ogóle będzie musiał wsiadać.",
                ],
                [
                    "Biuro Prasowe PATO odpowiedziało, że agencja „nie komentuje lądowań w trakcie lądowania”. Zwróciliśmy uwagę, że lądowanie już się skończyło. Biuro odpowiedziało, że w takim razie nie komentuje lądowań po lądowaniu, i odłożyło słuchawkę z należytą ostrożnością.",
                    "Minmus Petroleum ogłosiła, że wstrzymuje dostawy taniego paliwa „do czasu wyjaśnienia, ile go zostaje na samo hamowanie”. Agencja odpowiedziała, że zostaje dokładnie tyle, ile widać w kronice. Ubezpieczyciel poprosił o kopię tej odpowiedzi do swojej teczki.",
                ],
                [
                    "Ciąg dalszy nastąpi. Tym razem nie zapowiada go ubezpieczyciel, tylko kalendarz: kolejny wieczór lotów jest już zaplanowany.",
                    "Redakcja informuje, że numeracja części tej afery przekroczyła już liczbę rozdziałów naszej konstytucji redakcyjnej. Konstytucję poprawimy.",
                ],
            ],
            "en": [
                [
                    "The insurance affair, part {part_roman}: the insurer opens a department for one customer",
                    "Part {part_roman}: the ground files a counterclaim",
                    "The insurance affair, part {part_roman}: Kerbin Insurance Group celebrates an anniversary",
                ],
                [
                    "The chronicle records another hard landing in the folder kept on {pilot}: {ship}, {the_body}, at a measured {touchdown} m/s. This is part {part_roman} of a story we have followed since issue {first_ref}. Recent episodes: {prev_list}.",
                ],
                [
                    "Kerbin Insurance Group did not issue a statement this time. It issued an organisation chart. It shows a new Special Customer Department, unofficially known by the name on the folder. It has a manager, two desks and a coffee machine that the rules allow to be switched on only after a landing.",
                    "This time the ground spoke first, or rather the Association of Surface Owners, a body nobody had heard of until this morning. It has filed a counterclaim against the agency for ‘repeated disturbance of the ground’, with a photograph of a dent attached. The insurer found the claim so well drafted that it hired the author.",
                    "The insurer marked the latest episode with an anniversary dinner for the board. Place cards bore the name {ship} and the cake was shaped like a crater. The chairman thanked ‘the most loyal source of actuarial data in the company's history’. The applause lasted longer than the descent.",
                ],
                [
                    "‘We are not upset,’ says Chief Actuary Fiona Pemberton. ‘We have a table. Tables are never upset. Tables simply grow.’",
                    "‘Every episode improves our models,’ says Chief Actuary Fiona Pemberton. ‘A few more and we will predict the landing before the pilot climbs into the capsule. We are discussing whether the pilot will then still need to.’",
                ],
                [
                    "The PATO Press Office said the agency ‘does not comment on landings while they are in progress’. We pointed out that the landing had finished. The Press Office replied that it does not comment on landings after they finish either, and put the phone down very carefully.",
                    "Minmus Petroleum has suspended discount fuel ‘until it is clear how much is left for braking’. The agency replied that exactly as much is left as the chronicle shows. The insurer asked for a copy of that reply for its folder.",
                ],
                [
                    "To be continued. This time the sequel is announced not by the insurer but by the calendar: the next evening of flights is already booked.",
                    "We note that this affair now has more parts than our editorial charter has chapters. The charter will be amended.",
                ],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_return": {
        "tier": "feature", "angle": "insurance", "topics": ["insurance", "insurer", "scandal"], "institutions": ["insurer"],
        "times": {
            "pl": [
                [
                    "?series_days|Afera ubezpieczeniowa wraca po {series_days} dniach. Ubezpieczyciel odkurza teczkę",
                    "Afera ubezpieczeniowa wraca. Ubezpieczyciel twierdzi, że nigdy nie odeszła",
                ],
                [
                    "Kronika zapisała twarde lądowanie statku „{ship}” na {body_loc}: {touchdown} m/s według pomiaru. Za sterami: {pilot}. Ostatnie odcinki tej afery ukazały się w naszej gazecie jakiś czas temu ({prev_list}). Liczyliśmy, że na tym się skończy.",
                ],
                [
                    "Kerbin Insurance Group liczyła na coś przeciwnego. Teczka na nazwisko {pilot} czekała w archiwum na najniższej półce, „żeby nie musiała daleko spadać”. Dziś rano wróciła na biurko głównego aktuariusza. Według świadków wróciła sama.",
                ],
                [
                    "– Nie zamknęliśmy tej sprawy, tylko daliśmy jej odpocząć – mówi Waldemar Składka, główny aktuariusz. – Sprawy, tak jak piloci, czasem potrzebują przerwy. Potem wracają z nową energią i, co nas szczególnie cieszy, z nową prędkością.",
                ],
                [
                    "Biuro Prasowe PATO przypomina, że w przerwie agencja wykonała wiele spokojnych lotów. Ubezpieczyciel odpowiada, że spokojne loty go nie interesują, bo nie da się ich wyceniać z zapałem.",
                ],
                [
                    "Wznawiamy numerację części. Prosimy czytelników o cierpliwość. Ubezpieczyciel prosi o to samo, tylko z większym uśmiechem.",
                ],
            ],
            "en": [
                [
                    "?series_days|The insurance affair returns after {series_days} days. The insurer dusts off the folder",
                    "The insurance affair returns. The insurer claims it never left",
                ],
                [
                    "The chronicle records a hard landing by {ship} on {the_body} at a measured {touchdown} m/s, flown by {pilot}. The last episodes of this affair ran some time ago ({prev_list}). We had hoped that was the end of it.",
                ],
                [
                    "Kerbin Insurance Group had hoped for the opposite. The folder on {pilot} had been resting in the archive on the lowest shelf, ‘so it would not have far to fall’. This morning it was back on the chief actuary's desk. Witnesses say it walked there by itself.",
                ],
                [
                    "‘We never closed the case. We let it rest,’ says Chief Actuary Fiona Pemberton. ‘Cases, like pilots, sometimes need a break. Then they come back refreshed and, I am delighted to say, at speed.’",
                ],
                [
                    "The PATO Press Office points out that the agency flew many calm flights in the meantime. The insurer replies that calm flights do not interest it, because there is nothing to price with any enthusiasm.",
                ],
                [
                    "We are resuming the numbering of parts. We ask readers for patience. So does the insurer, with a wider smile.",
                ],
            ],
        },
        "official_by_part": _OFFICIAL_PARTS,
    },
    "insurance_soft": {
        "tier": "feature", "angle": "insurance", "topics": ["insurance", "insurer"], "institutions": ["insurer"],
        "times": {
            "pl": [
                [
                    "Afera ubezpieczeniowa, część {part_roman} i ostatnia. Klient wylądował nudno",
                    "Finał afery. Kerbin Insurance Group wypełnia kolumnę, na którą czekała od początku",
                ],
                [
                    "Kronika zapisała lądowanie statku „{ship}” na {body_loc} z prędkością {touchdown} m/s według pomiaru. Za sterami: {pilot}. To ten sam pilot, którego teczkę ubezpieczyciela opisywaliśmy w kolejnych odcinkach ({prev_list}).",
                ],
                [
                    "W siedzibie Kerbin Insurance Group zapadła cisza. Kolumnę „nudne lądowanie”, o której główny aktuariusz opowiadał nam z rozmarzeniem, trzeba było wreszcie wypełnić. Okazało się, że nikt nie pamięta, jak się to robi. Szukano instrukcji przez godzinę, aż znalazła się w teczce, w której nikt jej nie szukał: w teczce na nazwisko {pilot}.",
                ],
                [
                    "– Jesteśmy oczywiście bardzo zadowoleni – powiedział Waldemar Składka, główny aktuariusz, głosem, który według naszego reportera brzmiał jak pożegnanie z bliską osobą. – Spokojne lądowanie to sukces wszystkich stron. Zwłaszcza tej, która nie musi płacić.",
                ],
                [
                    "Minmus Petroleum zauważyła, że miękkie lądowanie zużywa więcej paliwa na hamowanie, i podniosła prognozę sprzedaży. Biuro Prasowe PATO ogłosiło dzień spokojnej powierzchni. Stowarzyszenie Właścicieli Powierzchni oficjalnie podziękowało agencji, po raz pierwszy w swojej, co prawda krótkiej, historii.",
                ],
                [
                    "Zamykamy tę aferę. Ubezpieczyciel zastrzega, że zamyka ją tylko do odwołania, i odwołanie, jak zapewnia, ma już napisane.",
                ],
            ],
            "en": [
                [
                    "The insurance affair, part {part_roman} and last: the customer landed boringly",
                    "The affair ends. Kerbin Insurance Group finally fills in the column it was waiting for",
                ],
                [
                    "The chronicle records {ship} touching down on {the_body} at a measured {touchdown} m/s, flown by {pilot}, the same pilot whose folder at the insurer we followed episode by episode ({prev_list}).",
                ],
                [
                    "Kerbin Insurance Group fell silent. The ‘boring landing’ column that the chief actuary used to describe so wistfully finally had to be filled in, and nobody could remember how. The instructions turned up after an hour in the one folder nobody thought to check: the folder kept on {pilot}.",
                ],
                [
                    "‘We are of course delighted,’ said Chief Actuary Fiona Pemberton, in a voice our reporter compared to a farewell at a railway station. ‘A calm landing is a success for everyone involved. Especially the party that does not have to pay.’",
                ],
                [
                    "Minmus Petroleum noted that soft landings burn more fuel on braking and raised its sales forecast. The PATO Press Office declared a day of calm surfaces. The Association of Surface Owners formally thanked the agency, for the first time in its admittedly short history.",
                ],
                [
                    "We are closing this affair. The insurer says it is closed only until further notice, and that the further notice is already drafted.",
                ],
            ],
        },
        "official": _INSURANCE_SOFT_OFFICIAL,
    },
    # ---------------------------------------------------------- registry
    "registry": {
        "tier": "feature", "angle": "office_procedure", "topics": ["naming", "registry", "bureaucracy"], "institutions": ["naming"],
        "times": {
            "pl": [
                [
                    "„{ship}” po raz {name_career_n}. Urząd prosi, by następny statek przyszedł z dowodem osobistym",
                    "Rejestr nazw, część {part_roman}. „{ship}” dostaje własne okienko",
                ],
                [
                    "Kronika zapisała start nr {name_career_n} pod nazwą „{ship}” w karcie lotów, za sterami: {pilot}. Komisja ds. Nazewnictwa Statków twierdzi, że jej system był na to przygotowany. System to pani z pieczątką i szuflada, która od pewnego czasu się nie domyka.",
                ],
                [
                    "?prev_list|Sprawę opisywaliśmy już wcześniej ({prev_list}). Od tamtej pory teczka „{ship}” dostała własną półkę, półka numer inwentarzowy, a numer przydzielono po konsultacji z tą samą Komisją. Ta ostatnia czynność trwała najdłużej, bo obie strony korzystały z jednego telefonu.",
                    "Na początku wystarczała jedna teczka. Teraz teczka ma własną półkę, półka numer inwentarzowy, a numer przydzielono po konsultacji z tą samą Komisją. Ta ostatnia czynność trwała najdłużej, bo obie strony korzystały z jednego telefonu.",
                ],
                [
                    "Komisja nie ustala, czy to ciągle ten sam egzemplarz, i zastrzega, że kronika tego nie wie. Wie tylko, że nazwa się zgadza, a ktoś musi rano otworzyć okienko. Dział Inżynierii zaproponował dopisywanie numerów do nazw i dostał do wypełnienia formularz „Uzasadnienie potrzeby cyfr”.",
                    "Komisja podkreśla, że nazwa to nie statek, a kronika nie wie, ile różnych statków nosiło już tę nazwę. Wie natomiast, ile razy tę nazwę wpisano, i to jej wystarcza do założenia osobnego rejestru. Rejestr ma już indeks, a indeks ma własny indeks.",
                ],
                [
                    "?insurance_part|Do urzędu zgłosił się dziś również przedstawiciel Kerbin Insurance Group. Zapytał, czy statek o tej nazwie jest objęty klauzulą ósmą z afery, którą opisujemy w odcinkach. Komisja odpowiedziała, że nazwy nie lądują. Ubezpieczyciel odpowiedział, że to się jeszcze okaże.",
                    "?other_recent|Komisja zwróciła przy okazji uwagę, że w ostatnich godzinach latał także {other_pilot}, ale jego statki nie zajmują dziś urzędowi okienka. Przewodnicząca nazwała to „wzorową różnorodnością”, a urzędnicy przyjęli tę uwagę z ulgą.",
                ],
                [
                    "Od jutra urząd prosi, by „{ship}” przychodził po decyzje osobiście. Urzędnicy przy okazji sprawdzą, czy petent mieści się w okienku.",
                    "Komisja ogłosiła konkurs na nową nazwę statku. Pierwsze zgłoszenie wpłynęło po minucie. Brzmiało „{ship}”.",
                ],
            ],
            "en": [
                [
                    "{ship}, launch number {name_career_n}. The registry asks the next vessel to bring photo ID",
                    "The name registry, part {part_roman}: {ship} gets a service window of its own",
                ],
                [
                    "The chronicle records launch number {name_career_n} under the name {ship} in the flight log, flown by {pilot}. The Naming Office says its system was ready for this. The system is a clerk with a stamp and a drawer that stopped closing some time ago.",
                ],
                [
                    "?prev_list|We have covered this before ({prev_list}). Since then the {ship} folder has acquired a shelf, the shelf a registry number, and the number was assigned after consulting the same office. That took longest, because both sides had to use the same telephone.",
                    "At first one folder was enough. Now the folder has a shelf, the shelf has a registry number, and the number was assigned after consulting the same office. That took longest, because both sides had to use the same telephone.",
                ],
                [
                    "The office does not claim this is the same craft and stresses that the chronicle cannot tell. It knows only that the name is familiar and somebody has to open the window in the morning. Engineering proposed adding numbers to names and was handed a form called ‘Justification for Digits’.",
                    "The office stresses that a name is not a vessel and that the chronicle cannot tell how many vessels have carried this one. It does know how often the name has been entered, which is enough for a register of its own. The register now has an index, and the index has an index.",
                ],
                [
                    "?insurance_part|A representative of Kerbin Insurance Group also called at the office today, asking whether a vessel of this name was covered by clause 8 from the affair we have been reporting in parts. The office said names do not land. The insurer said that remains to be seen.",
                    "?other_recent|The office also noted that {other_pilot} has flown in the last few hours without needing a window of their own today. The chair called this ‘exemplary diversity’. The clerks took it as a relief.",
                ],
                [
                    "From tomorrow {ship} must collect its paperwork in person. The clerks will use the visit to check whether the applicant fits through the window.",
                    "The office has launched a competition for a new vessel name. The first entry arrived within a minute. It read ‘{ship}’.",
                ],
            ],
        },
    },
    # ---------------------------------------------------------- a pilot's first expedition to the Mun
    # Three milestones, three stories. A flyby is not an orbit and an orbit is
    # not a landing; no text says a vessel stays in orbit, because the
    # chronicle records reaching an orbit and nothing about what follows.
    "mun_flyby": {
        "tier": "feature", "topics": ["first", "expedition", "flyby"], "institutions": [],
        "times": {
            "pl": [
                [
                    "Statek „{ship}” minął {body}. Kronika zapisuje przelot i ani słowa więcej",
                    "{body} z bliska, bez zatrzymywania. Pierwszy przelot w karcie lotów, za sterami: {pilot}",
                ],
                ["Statek „{ship}” wszedł w strefę wpływu {body_gen} i opuścił ją podczas tego samego lotu. Za sterami: {pilot}. To pierwszy przelot obok tego ciała w karcie lotów tego pilota. Orbity ani lądowania kronika przy tym nie zapisała."],
                ["Sekretariat przygotował dwie pieczątki, „orbita” i „lądowanie”. Kontrola lotu odesłała obie i zamówiła trzecią: „przelot”. Zamówienie dogoniło statek dopiero po zamknięciu depeszy."],
                [
                    "?agency_first|Żaden statek agencji nie ma w kronice wcześniejszego przelotu obok {body_gen}. Dział Kartografii, który dotąd rysował {body} z pamięci, dostał wreszcie powód, żeby poprawić szkic.",
                    "?other_before|W kronice jest już wcześniejszy przelot obok {body_gen}, za sterami: {other_pilot}. Dzisiejszy jest pierwszy w karcie, którą prowadzi {pilot}, i tylko tyle twierdzimy.",
                ],
                ["Rubryki „orbita” i „lądowanie” przy tym pilocie i tym ciele zostają puste. Nie wypełniamy ich na zapas."],
            ],
            "en": [
                [
                    "{ship} passes {the_body}. The chronicle records a flyby and not a word more",
                    "{the_body}, close up and without stopping: a first flyby on record for {pilot}",
                ],
                ["{ship} entered the sphere of influence of {the_body} and left it during the same flight. At the controls: {pilot}. It was the pilot's first recorded flyby of this body. No orbit and no landing were recorded on that pass."],
                ["The desk prepared two rubber stamps, ‘orbit’ and ‘landing’. Flight Control sent both back and ordered a third: ‘flyby’. The order caught up with the vessel just after press time."],
                [
                    "?agency_first|No agency vessel has an earlier flyby of {the_body} on record. Cartography, which had been drawing the place from memory, finally has a reason to correct the sketch.",
                    "?other_before|The chronicle already holds an earlier flyby of {the_body}, flown by {other_pilot}. Today's is the first in the log kept for {pilot}, and that is all we claim.",
                ],
                ["The boxes marked ‘orbit’ and ‘landing’ for this pilot and this body stay empty. We do not fill them in advance."],
            ],
        },
        "official": {
            "pl": [
                [
                    "Agencja była w pobliżu {body_gen}. Dyrekcja prosi, by nie mylić tego z byciem na miejscu",
                    "Przelot obok {body_gen} zgodny z kroniką. Orbita i lądowanie pozostają w planach",
                ],
                ["Statek „{ship}” przeleciał obok {body_gen}. Za sterami: {pilot}. Kronika zapisała wejście w strefę wpływu i wyjście z niej. To pierwszy taki zapis w karcie lotów tego pilota."],
                ["Biuro Prasowe ogłosiło „obecność agencji w rejonie {body_gen}”. Mechanika Lotu dopisała godziny wejścia i wyjścia, żeby obecność miała początek i koniec. Dopisek jest dłuższy od komunikatu."],
                ["Dyrekcja potwierdza, że orbita i lądowanie pozostają w planach agencji. W kronice ich nie ma i Dyrekcja, co odnotowujemy z uznaniem, nie twierdzi inaczej."],
                ["Gratulujemy pilotowi drogi tam. Kolejne etapy kronika opisze osobno, kiedy będzie miała co opisać."],
            ],
            "en": [
                [
                    "The agency has been near {the_body}. The board asks that this not be confused with being there",
                    "Flyby of {the_body} matches the chronicle. An orbit and a landing remain in the plans",
                ],
                ["{ship}, flown by {pilot}, has flown past {the_body}. The chronicle records it entering the sphere of influence and leaving again. It is the first such entry in this pilot's log."],
                ["The Press Office announced ‘the agency's presence in the vicinity of {the_body}’. Flight Dynamics attached the entry and exit times, giving the presence a beginning and an end. The footnote is longer than the statement."],
                ["The board confirms that an orbit and a landing remain in the agency's plans. Neither is in the chronicle, and the board, to its credit, does not say otherwise."],
                ["Congratulations to the pilot on the way there. The chronicle will describe the next stages separately, when it has something to describe."],
            ],
        },
    },
    "mun_orbit": {
        "tier": "feature", "topics": ["first", "expedition", "orbit"], "institutions": [],
        "times": {
            "pl": [
                [
                    "Statek „{ship}” na orbicie {body_gen}. Kronika potwierdza orbitę i nie obiecuje, jak długo potrwa",
                    "Orbita {body_gen} w karcie lotów. Za sterami: {pilot}",
                ],
                [
                    "?alt_km|Kronika zapisała orbitę statku „{ship}” wokół {body_gen}. Za sterami: {pilot}. W chwili potwierdzenia orbity statek był {alt_km} km nad powierzchnią. To pierwsza orbita tego ciała w karcie lotów tego pilota.",
                    "?alt_unknown|Kronika zapisała orbitę statku „{ship}” wokół {body_gen}. Za sterami: {pilot}. Wysokości w chwili potwierdzenia kronika nie zapisała. To pierwsza orbita tego ciała w karcie lotów tego pilota.",
                ],
                ["Z tego odczytu nie wiemy, jak długo statek na niej zostanie. Agencja napisała „trwale”. Poprosiliśmy o dowód i dostaliśmy drugi egzemplarz komunikatu."],
                ["?prev_list|W karcie lotów tego pilota jest już przelot obok {body_gen} ({prev_list}). Wtedy skończyło się na minięciu celu. Dziś statek został na tyle długo, by telemetria uznała to za orbitę."],
                [
                    "?agency_first|To zarazem pierwsza orbita {body_gen} w kronice całej agencji. Dział Kartografii dostał polecenie, by dorysować na mapie pętlę. Zapytał, czy ołówkiem. Odpowiedzieliśmy, że na razie ołówkiem.",
                    "?other_before|Kronika ma już wcześniejszą orbitę {body_gen}, za sterami: {other_pilot}. Dzisiejsza jest pierwsza w karcie, którą prowadzi {pilot}. Agencja ma więc w kronice dwie orbity tego ciała i żadnego dowodu, że któryś ze statków jest tam do dziś.",
                ],
                ["Lądowania na {body_loc} w tej karcie lotów nie ma. Gdy kronika je zapisze, dostanie własny tekst. Nie dopisujemy go do tego."],
            ],
            "en": [
                [
                    "{ship} in orbit of {the_body}. The chronicle confirms the orbit and promises nothing about how long",
                    "An orbit of {the_body} enters the log, flown by {pilot}",
                ],
                [
                    "?alt_km|The chronicle records {ship} in orbit of {the_body}, flown by {pilot}. When the orbit was confirmed the vessel was {alt_km} km above the surface. It is that pilot's first orbit of this body on record.",
                    "?alt_unknown|The chronicle records {ship} in orbit of {the_body}, flown by {pilot}. The chronicle did not record the altitude at confirmation. It is that pilot's first orbit of this body on record.",
                ],
                ["That reading cannot tell us how long the craft will stay in orbit. The agency wrote ‘lasting’. We asked for proof and got another copy of the statement."],
                ["?prev_list|This pilot's log already holds a flyby of {the_body} ({prev_list}). That one ended with the destination going past the window. This time the vessel stayed long enough for the telemetry to call it an orbit."],
                [
                    "?agency_first|It is also the first orbit of {the_body} in the whole agency's chronicle. Cartography was told to add a loop to the map and asked whether to use pencil. For now, we said, pencil.",
                    "?other_before|The chronicle already holds an earlier orbit of {the_body}, flown by {other_pilot}. Today's is the first in the log kept for {pilot}. That gives the agency two recorded orbits of this body and no evidence that either vessel is still up there.",
                ],
                ["There is no landing on {the_body} in this log. When the chronicle records one it will get a text of its own. We are not adding it to this one."],
            ],
        },
        "official": {
            "pl": [
                [
                    "Orbita {body_gen} osiągnięta. Agencja potwierdza to, co potwierdza kronika, i ani metra więcej",
                    "Statek „{ship}” na orbicie {body_gen}. Biuro Prasowe skreśla z komunikatu słowo „na zawsze”",
                ],
                [
                    "?alt_km|Statek „{ship}” osiągnął orbitę {body_gen}. Za sterami: {pilot}. Wysokość w chwili potwierdzenia orbity: {alt_km} km. To pierwsza orbita tego ciała zapisana w karcie lotów tego pilota.",
                    "?alt_unknown|Statek „{ship}” osiągnął orbitę {body_gen}. Za sterami: {pilot}. Wysokości w chwili potwierdzenia kronika nie zapisała. To pierwsza orbita tego ciała zapisana w karcie lotów tego pilota.",
                ],
                ["Po potwierdzeniu orbity w Centrum Lotów rozdano mapy {body_gen}. Na mapach oznaczono już sekretariat przyszłej bazy. Miejsce lądowania wciąż pozostawiono do ustalenia."],
            ],
            "en": [
                [
                    "Orbit of {the_body} achieved. The agency confirms what the chronicle confirms and not a metre more",
                    "{ship} in orbit of {the_body}. The Press Office strikes the word ‘forever’ from its statement",
                ],
                [
                    "?alt_km|{ship}, flown by {pilot}, has reached orbit of {the_body}. Altitude when the orbit was confirmed: {alt_km} km. It is the first orbit of this body in this pilot's log.",
                    "?alt_unknown|{ship}, flown by {pilot}, has reached orbit of {the_body}. The chronicle did not record the altitude at confirmation. It is the first orbit of this body in this pilot's log.",
                ],
                ["After orbit confirmation, Mission Control handed out maps of {the_body}. The future base already has a reception desk marked on them. The landing site is still to be decided."],
            ],
        },
    },
    "mun_landing": {
        "tier": "special", "topics": ["congrats", "first", "expedition", "landing"], "institutions": [],
        "times": {
            "pl": [
                [
                    "Statek „{ship}” wylądował na {body_loc}. Pierwsze lądowanie w karcie lotów, za sterami: {pilot}",
                    "{body}: lądowanie zapisane. Przelot i orbita to były inne historie",
                ],
                [
                    "?touchdown_calm|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Zmierzona prędkość przyziemienia: {touchdown} m/s. To pierwsze lądowanie na tym ciele w karcie lotów tego pilota.",
                    "?touchdown_hard|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Zmierzona prędkość przyziemienia: {touchdown} m/s, czyli twardo. Kronika zapisała je mimo to jako lądowanie, pierwsze na tym ciele w karcie lotów tego pilota.",
                    "?touchdown_unmeasured|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Prędkości przyziemienia nie zmierzono. To pierwsze lądowanie na tym ciele w karcie lotów tego pilota.",
                ],
                ["To trzecia z trzech rzeczy, które łatwo pomylić. Przelot to minięcie celu, orbita to okrążanie go, lądowanie to grunt pod statkiem. Kronika zapisuje każdą z nich osobno i dopiero dziś ma tę ostatnią. Sprawdziliśmy zapis dwa razy, z przyzwyczajenia. Zgadza się."],
                ["?prev_list|Wcześniejsze etapy tej drogi opisywaliśmy osobno ({prev_list}). Żaden z tamtych tekstów nie obiecywał lądowania i dlatego dziś nie musimy niczego prostować."],
                [
                    "?mun_orbit_before|Orbitę {body_gen} kronika zapisała w tej karcie lotów wcześniej, jako osobne zdarzenie. Między orbitą a gruntem jest zejście, którego żaden komunikat nie wykona za pilota. To zejście jest dziś w kronice.",
                    "?mun_no_orbit|Orbity {body_gen} przed tym lądowaniem w tej karcie lotów nie ma. Nie znaczy to, że jej nie było. Znaczy, że kronika jej nie zapisała, a my piszemy tylko o tym, co zapisała.",
                ],
                [
                    "?agency_first|To również pierwsze lądowanie na {body_loc} w kronice całej agencji. Agencja ogłosi je jutro jako sukces instytucji. Dziś, zanim zdąży, zapisujemy, że statek posadziła jedna osoba.",
                    "?other_before|Pierwsze lądowanie agencji na {body_loc} kronika zapisała wcześniej, za sterami: {other_pilot}. Dzisiejsze jest pierwsze w karcie, którą prowadzi {pilot}. Kronika ma więc na {body_loc} lądowania obojga pilotów agencji.",
                ],
                ["Czy statek „{ship}” stamtąd wystartuje, kronika jeszcze nie wie. Gdy się dowie, napiszemy. Dziś piszemy tylko, że wylądował."],
            ],
            "en": [
                [
                    "{ship} has landed on {the_body}: a first landing on record for {pilot}",
                    "{the_body}: a landing on record. The flyby and the orbit were other stories",
                ],
                [
                    "?touchdown_calm|The chronicle records {ship} landing on {the_body}, flown by {pilot}, at a measured {touchdown} m/s. It is that pilot's first landing on this body on record.",
                    "?touchdown_hard|The chronicle records {ship} landing on {the_body}, flown by {pilot}, at a measured {touchdown} m/s, which is hard. The chronicle filed it as a landing all the same, that pilot's first on this body on record.",
                    "?touchdown_unmeasured|The chronicle records {ship} landing on {the_body}, flown by {pilot}. The touchdown speed was not measured. It is that pilot's first landing on this body on record.",
                ],
                ["This is the third of three things that are easy to confuse. A flyby is going past, an orbit is going round, a landing is ground under the vessel. The chronicle records each separately and only today holds the last. We checked the entry twice, out of habit. It stands."],
                ["?prev_list|We covered the earlier stages of this road separately ({prev_list}). None of those pieces promised a landing, which is why there is nothing to correct today."],
                [
                    "?mun_orbit_before|The chronicle recorded an orbit of {the_body} in this log earlier, as a separate event. Between an orbit and the ground there is a descent that no press release can fly on a pilot's behalf. That descent is in the chronicle today.",
                    "?mun_no_orbit|This log holds no orbit of {the_body} before the landing. That does not mean there was none. It means the chronicle did not record one, and we write only about what it recorded.",
                ],
                [
                    "?agency_first|It is also the first landing on {the_body} in the whole agency's chronicle. Tomorrow the agency will announce it as an institutional success. Today, before it can, we note that one person put the vessel down.",
                    "?other_before|The agency's first landing on {the_body} was recorded earlier, flown by {other_pilot}. Today's is the first in the log kept for {pilot}. The chronicle now holds landings there by both of the agency's pilots.",
                ],
                ["Whether {ship} will take off again, the chronicle does not yet know. When it does, we will write it. Today we write only that it landed."],
            ],
        },
        "official": {
            "pl": [
                [
                    "Statek „{ship}” wylądował na {body_loc}. Agencja oddaje pierwszą stronę kronice",
                    "Lądowanie na {body_loc}. Dyrekcja prosi o ciszę, żeby było słychać fakt",
                ],
                [
                    "?touchdown_calm|Statek „{ship}” wylądował na {body_loc}. Za sterami: {pilot}. Zmierzona prędkość przyziemienia: {touchdown} m/s. To pierwsze lądowanie na tym ciele zapisane w karcie lotów tego pilota.",
                    "?touchdown_hard|Statek „{ship}” wylądował na {body_loc}. Za sterami: {pilot}. Zmierzona prędkość przyziemienia: {touchdown} m/s. Agencja nie nazywa tej prędkości łagodną i nie zamierza. To pierwsze lądowanie na tym ciele zapisane w karcie lotów tego pilota.",
                    "?touchdown_unmeasured|Statek „{ship}” wylądował na {body_loc}. Za sterami: {pilot}. Prędkości przyziemienia nie zmierzono, więc agencja jej nie podaje. To pierwsze lądowanie na tym ciele zapisane w karcie lotów tego pilota.",
                ],
                ["Biuro Prasowe miało gotowy komunikat od dnia, w którym kronika zapisała pierwszy start agencji. Brakowało w nim tylko nazwy statku, pilota i lądowania. Dziś uzupełniono wszystkie trzy pola i okazało się, że reszta komunikatu jest zbędna."],
                ["Dyrekcja przypomina, że przelot, orbita i lądowanie to trzy osobne pozycje programu i każda ma w kronice własny wpis albo własne puste miejsce. Dział Planowania skreślił dziś trzecią. Zrobił to osobiście dyrektor, który zwykle skreśla tylko wydatki."],
                ["?prev_list|Wcześniejsze etapy tej drogi biuletyn opisał osobno ({prev_list})."],
                ["Gratulacje dla pilota. W tej rubryce kroniki było dotąd puste miejsce. Dziś jest w niej fakt i Biuro Prasowe niczego do niego nie dopisuje."],
            ],
            "en": [
                [
                    "{ship} has landed on {the_body}. The agency hands its front page to the chronicle",
                    "A landing on {the_body}. The board asks for quiet so the fact can be heard",
                ],
                [
                    "?touchdown_calm|{ship}, flown by {pilot}, has landed on {the_body} at a measured {touchdown} m/s. It is the first landing on this body in this pilot's log.",
                    "?touchdown_hard|{ship}, flown by {pilot}, has landed on {the_body} at a measured {touchdown} m/s. The agency does not call that speed gentle and does not intend to. It is the first landing on this body in this pilot's log.",
                    "?touchdown_unmeasured|{ship}, flown by {pilot}, has landed on {the_body}. The touchdown speed was not measured, so the agency does not quote one. It is the first landing on this body in this pilot's log.",
                ],
                ["The Press Office has had a statement ready since the day the chronicle recorded the agency's first launch. It lacked only the vessel, the pilot and the landing. All three blanks were filled in today, at which point the rest of the statement turned out to be unnecessary."],
                ["The board reminds staff that a flyby, an orbit and a landing are three separate items on the programme, each with its own entry in the chronicle or its own blank. Planning crossed off the third today. The director did it personally, and he usually crosses off only expenses."],
                ["?prev_list|The bulletin covered the earlier stages of this road separately ({prev_list})."],
                ["Congratulations to the pilot. This line of the chronicle used to be blank. Today it holds a fact, and the Press Office is adding nothing to it."],
            ],
        },
    },
    # ---------------------------------------------------------- first landing on a new world
    "first_world": {
        "tier": "special", "topics": ["congrats", "first", "monument"], "institutions": ["press"],
        "official": {
            "pl": [
                [
                    "{body}. Pierwsze lądowanie agencji. Dyrekcja oddaje głos kronice",
                    "Pierwsze lądowanie na {body_loc}. Agencja ogłasza dzień wolny, pomnik kaczki dostaje szalik",
                ],
                ["Statek „{ship}” wylądował na {body_loc}. Za sterami: {pilot}. To pierwsze odnotowane w kronice lądowanie agencji na tym ciele niebieskim."],
                [
                    "Biuro Prasowe przygotowało trzy wersje przemówienia. W każdej agencja gratulowała sama sobie, dopóki kartki nie zabrała osoba odpowiedzialna za sprawdzanie faktów. Na zwolnionym miejscu udało się wreszcie wpisać pilota.",
                    "Dyrekcja ogłosiła dzień wolny dla wszystkich pracowników, którzy byli w hali podczas lądowania. Lista obecności okazała się dłuższa niż lista pracowników. Dział Kadr bada sprawę, ale bez pośpiechu, bo też ma dzień wolny.",
                ],
                [
                    "Pomnik kaczki przeniesiono przed główne wejście i dostał szalik w barwach agencji. Komisja Obiektów Stałych zaprotestowała, bo obiekt stały po przeniesieniu staje się ruchomy. Dyrekcja zezwoliła mu pozostać ruchomym do końca świętowania.",
                ],
                [
                    "?pilot_bodies|To już {pilot_bodies}. ciało niebieskie z lądowaniem w karcie lotów tego pilota. Dział Kartografii prosi o nieco wolniejsze tempo, bo kończą mu się pinezki w kolorze agencji.",
                    "?other_recent|Gratulacje nadeszły też od drugiej osoby, która latała tego samego wieczoru: {other_pilot}. Ściślej: przesłało je Biuro Prasowe w imieniu pilota, bo piloci w tej gazecie nie zabierają głosu. Biuro zapewnia, że gratulacje były szczere, i dołączyło do nich wykres.",
                ],
                ["Gratulacje dla pilota. Jeszcze wczoraj ta rubryka kroniki była pusta. Dziś jest w niej fakt, do którego żaden rzecznik nie musi dopisywać przymiotników."],
            ],
            "en": [
                [
                    "{the_body}: the agency's first landing. The board lets the chronicle speak",
                    "First landing on {the_body}. The agency declares a holiday and the duck statue gets a scarf",
                ],
                ["{ship}, flown by {pilot}, has landed on {the_body}. It is the agency's first landing there on record."],
                [
                    "The press office drafted three speeches, each congratulating itself, until the fact checker confiscated the pages. That left room for the one person we had meant to thank.",
                    "The board declared a day off for everyone who was in the hall during the landing. The attendance list turned out to be longer than the staff list. HR is looking into it, though not urgently, since HR has the day off too.",
                ],
                ["The duck statue was moved to the front entrance and given a scarf in agency colours. The Committee for Fixed Objects objected that a moved object is no longer fixed. The board granted it permission to be movable until the party ends."],
                [
                    "?pilot_bodies|That makes {pilot_bodies} worlds with a landing in this pilot's log. Cartography asks for a slightly slower pace: it is running out of pins in agency colours.",
                    "?other_recent|Congratulations also came from {other_pilot}, who flew the same evening. Strictly speaking they came from the Press Office on the pilot's behalf, since pilots do not speak in this paper. The office assures us they were sincere and attached a chart.",
                ],
                ["Congratulations to the pilot. Yesterday this line of the chronicle was blank. Today it holds a fact that needs no adjectives from any spokesperson."],
            ],
        },
    },
    # ---------------------------------------------------------- the race between the two pilots
    "race_catchup_orbit": {
        "tier": "feature", "topics": ["race", "rivalry", "feud"], "institutions": ["leaks", "press"],
        "times": {
            "pl": [
                [
                    "Wyścig do światów, odsłona {part_roman}. {pilot} dogania na orbicie {body_gen}",
                    "Na orbicie {body_gen} jest już tłoczno. {pilot} dołącza do wyścigu",
                ],
                [
                    "?other_days|Kronika zapisała orbitę statku „{ship}” wokół {body_gen}. Za sterami: {pilot}. Kronika ma już jednak na tej orbicie wpis sprzed {other_days} dni, za sterami: {other_pilot}.",
                    "?other_today|Kronika zapisała orbitę statku „{ship}” wokół {body_gen}. Za sterami: {pilot}. Kronika ma już jednak na tej orbicie wpis z tego samego dnia, za sterami: {other_pilot}.",
                    "?other_yesterday|Kronika zapisała orbitę statku „{ship}” wokół {body_gen}. Za sterami: {pilot}. Kronika ma już jednak na tej orbicie wpis z poprzedniego dnia, za sterami: {other_pilot}.",
                ],
                [
                    "?other_issue|Pierwszą orbitę opisaliśmy w wydaniu nr {other_issue}. Od tamtej pory w redakcji krąży tabela, na której obaj piloci mają po jednej kolumnie, a {body} po jednym wierszu. Dziś w wierszu {body_gen} pojawił się drugi znaczek. Grafik zapytał, czy ma go rysować mniejszym, skoro jest drugi. Odmówiliśmy.",
                    "Od pewnego czasu w redakcji krąży tabela, na której obaj piloci mają po jednej kolumnie, a każde ciało niebieskie po jednym wierszu. Dziś w wierszu {body_gen} pojawił się drugi znaczek. Grafik zapytał, czy ma go rysować mniejszym, skoro jest drugi. Odmówiliśmy.",
                ],
                [
                    "KerbalLeaks twierdzi, że ma dowody na „tajny pakt o wspólnym kierunku lotów”. Dowodem jest mapa układu, na której obaj piloci patrzą na te same planety. Odpowiedzieliśmy, że układ ma ograniczoną liczbę planet. KerbalLeaks uważa, że to właśnie jest najbardziej podejrzane.",
                    "Biuro Prasowe PATO zabroniło używać słowa „wyścig”. Zaproponowało „równoległą eksplorację przestrzeni wspólnej”. Używamy obu, w zależności od tego, ile mamy miejsca w nagłówku.",
                ],
                [
                    "Tabelę wywieszamy w holu. Wolne kratki czekają na kolejne światy i na pilota, który zapisze je w kronice jako pierwszy.",
                ],
            ],
            "en": [
                [
                    "The race for worlds, round {part_roman}: {pilot} catches up in orbit of {the_body}",
                    "Orbit of {the_body} is getting crowded as {pilot} joins the race",
                ],
                [
                    "?other_days|The chronicle records {ship} in orbit of {the_body}, flown by {pilot}. {other_pilot} got there first, in the chronicle's sense, {other_days} days earlier.",
                    "?other_today|The chronicle records {ship} in orbit of {the_body}, flown by {pilot}. {other_pilot} got there first, in the chronicle's sense, earlier the same day.",
                    "?other_yesterday|The chronicle records {ship} in orbit of {the_body}, flown by {pilot}. {other_pilot} got there first, in the chronicle's sense, a day earlier.",
                ],
                [
                    "?other_issue|We covered the first orbit in issue {other_issue}. Since then a chart has been circulating in the newsroom with a column for each pilot and a row for each world. Today the row for {the_body} got its second tick. The designer asked whether a second tick should be drawn smaller. We said no.",
                    "A chart has been circulating in the newsroom with a column for each pilot and a row for each world. Today the row for {the_body} got its second tick. The designer asked whether a second tick should be drawn smaller. We said no.",
                ],
                [
                    "KerbalLeaks claims to have evidence of a ‘secret pact on flight directions’. The evidence is a map of the system on which both pilots are looking at the same planets. We pointed out that the system has a limited number of planets. KerbalLeaks considers that the most suspicious part.",
                    "The PATO Press Office has banned the word ‘race’ and proposed ‘parallel exploration of shared space’. We use both, depending on the width of the headline.",
                ],
                ["The chart now hangs in the lobby. Its empty boxes are waiting for more worlds and for whichever pilot gets the next one into the chronicle first."],
            ],
        },
        "official": {
            "pl": [
                ["Dwóch pilotów, jedna orbita {body_gen}. Agencja ogłasza remis, choć nikt o niego nie prosił"],
                ["Statek „{ship}” osiągnął orbitę {body_gen}. Za sterami: {pilot}. Kronika ma już na tej orbicie również {other_pilot}. Agencja z radością informuje, że oba jej piloty, przepraszamy, obaj jej piloci, byli tam, gdzie trzeba."],
                ["Biuro Prasowe dba o równe traktowanie pilotów z dokładnością do litery. Komunikaty o obu orbitach mają tę samą długość, a gdy jedno nazwisko jest krótsze, dział korekty dopisuje mu przecinek. Przy dzisiejszym komunikacie zabrakło przecinków i trzeba było zamówić nowe."],
                ["Dyrekcja przypomina, że w agencji nie ma wyścigów, są wyłącznie kolejne etapy wspólnego programu. Kolejność etapów ustala kronika, a kronika, jak zaznacza Dyrekcja, nikomu nie kibicuje."],
                ["Gratulujemy pilotowi. Kolejna orbita, kolejny dowód, że program kosmiczny mieści dwie osoby naraz, i to bez dopłaty."],
            ],
            "en": [
                ["Two pilots, one orbit of {the_body}. The agency declares a draw nobody asked for"],
                ["{ship}, flown by {pilot}, has reached orbit of {the_body}, where the chronicle already lists {other_pilot}. The agency is pleased to announce that both its pilots have been where they should be."],
                ["The Press Office treats both pilots equally down to the letter. Announcements about the two orbits are exactly the same length; when one name is shorter, the proofreaders add a comma. Today's announcement ran out of commas and more had to be ordered."],
                ["The board reminds staff that there are no races at the agency, only successive stages of a shared programme. The chronicle decides the order of the stages and, the board stresses, supports nobody."],
                ["Congratulations to the pilot. Another orbit, more proof that a space programme can seat two at no extra charge."],
            ],
        },
    },
    "race_catchup_landing": {
        "tier": "feature", "topics": ["race", "rivalry", "feud"], "institutions": ["leaks", "surface"],
        "times": {
            "pl": [
                [
                    "Wyścig do światów, odsłona {part_roman}. Na {body_loc} stoją już dwa statki agencji",
                    "Drugie lądowanie agencji na {body_loc}. Biuro Odzysku Infrastruktury liczy majątek",
                ],
                [
                    "?other_days|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Pierwsze lądowanie agencji na tym ciele kronika zapisała {other_days} dni wcześniej, za sterami: {other_pilot}.",
                    "?other_today|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Pierwsze lądowanie agencji na tym ciele kronika zapisała jeszcze tego samego dnia, za sterami: {other_pilot}.",
                    "?other_yesterday|Kronika zapisała lądowanie statku „{ship}” na {body_loc}. Za sterami: {pilot}. Pierwsze lądowanie agencji na tym ciele kronika zapisała dzień wcześniej, za sterami: {other_pilot}.",
                ],
                [
                    "Biuro Odzysku Infrastruktury rozpoczęło inwentaryzację. Na {body_loc} stoi, według jego słów, „rosnący majątek agencji”. Dyrektor Teofil Złom wysłał tam ankietę z pytaniem o stan techniczny. Ankieta wróci, gdy ktoś poleci ją odebrać.",
                ],
                [
                    "?other_issue|Pierwsze lądowanie opisywaliśmy w wydaniu nr {other_issue}. Wtedy KerbalLeaks pisał o „samotnej placówce”. Dziś pisze o „osiedlu” i domaga się wyjaśnień, kto pozwolił na zabudowę bez planu zagospodarowania.",
                    "KerbalLeaks pisał dotąd o „samotnej placówce”. Dziś pisze o „osiedlu” i domaga się wyjaśnień, kto pozwolił na zabudowę bez planu zagospodarowania.",
                ],
                ["Tabela wyścigu w redakcyjnym holu ma od dziś dwa znaczki w wierszu {body_gen}. Wolne kratki obok czekają na następne światy."],
            ],
            "en": [
                [
                    "The race for worlds, round {part_roman}: two agency craft now stand on {the_body}",
                    "{pilot} lands where {other_pilot} already has. Asset Recovery starts counting",
                ],
                [
                    "?other_days|The chronicle records {ship} landing on {the_body}, flown by {pilot}. The agency's first landing there belongs to {other_pilot}, {other_days} days earlier.",
                    "?other_today|The chronicle records {ship} landing on {the_body}, flown by {pilot}. The agency's first landing there belongs to {other_pilot}, earlier the same day.",
                    "?other_yesterday|The chronicle records {ship} landing on {the_body}, flown by {pilot}. The agency's first landing there belongs to {other_pilot}, a day earlier.",
                ],
                ["The Infrastructure Recovery Office has begun an inventory. {the_body} now holds what it calls ‘a growing portfolio of agency assets’. Director Theo Scrap sent a questionnaire about their condition. It will come back when someone flies out to collect it."],
                [
                    "?other_issue|We covered the first landing in issue {other_issue}, when KerbalLeaks wrote of a ‘lonely outpost’. Today it writes of a ‘housing estate’ and demands to know who approved building without a zoning plan.",
                    "KerbalLeaks used to write of a ‘lonely outpost’. Today it writes of a ‘housing estate’ and demands to know who approved building without a zoning plan.",
                ],
                ["The race chart in our lobby now has two ticks in the row for {the_body}. The empty boxes next to it are waiting for the next worlds."],
            ],
        },
    },
    "race_lead": {
        "tier": "feature", "topics": ["race", "rivalry"], "institutions": ["leaks"],
        "times": {
            "pl": [
                [
                    "Wyścig do światów, odsłona {part_roman}. Pierwsza orbita {body_gen} w kronice, za sterami: {pilot}",
                    "{body}: nowa kratka w tabeli i pierwszy znaczek. Za sterami: {pilot}",
                ],
                ["Kronika zapisała orbitę statku „{ship}” wokół {body_gen}, z wysokością {alt_km} km w chwili potwierdzenia orbity. Za sterami: {pilot}. To pierwsza zapisana orbita agencji wokół tego ciała. Drugi pilot, {other_pilot}, też latał tego wieczoru, ale gdzie indziej."],
                ["W redakcyjnej tabeli wyścigu wiersz {body_gen} był dotąd pusty. Grafik dorysował pierwszy znaczek i, zgodnie z naszym regulaminem, zostawił obok drugą kratkę w tym samym rozmiarze. Nie przesądzamy, kiedy się zapełni. Przesądzamy tylko, że będzie na nią miejsce."],
                [
                    "KerbalLeaks donosi o „ostrej rywalizacji w łonie agencji” i jako dowód publikuje zdjęcie dwóch kubków w hali kontroli lotów. Kubki stoją w różnej odległości od monitora. Agencja twierdzi, że to kwestia długości kabla. KerbalLeaks pyta, czyjego.",
                    "Biuro Prasowe zapewnia, że w agencji nie ma wyścigów. Jednocześnie zamówiło drugą tablicę wyników, „na wypadek gdyby pierwsza stała się zbyt jednostronna”.",
                ],
                ["?prev_list|Poprzednie odsłony wyścigu: {prev_list}. Kolejna, jak co wieczór, zależy od tego, kto pierwszy dotrze dalej.", "Kolejna odsłona, jak co wieczór, zależy od tego, kto pierwszy dotrze dalej."],
            ],
            "en": [
                [
                    "The race for worlds, round {part_roman}: {pilot} is first in orbit of {the_body}",
                    "{the_body}: a new row on the chart and its first tick, for {pilot}",
                ],
                ["The chronicle records {ship} in orbit of {the_body}, at {alt_km} km when the orbit was confirmed, flown by {pilot}. It is the agency's first recorded orbit there. The other pilot, {other_pilot}, was flying the same evening, elsewhere."],
                ["The row for {the_body} on the newsroom's race chart was blank until now. The designer drew the first tick and, under our house rules, left a second box of the same size beside it. We do not predict when it will be filled. We only promise it will fit."],
                [
                    "KerbalLeaks reports ‘fierce rivalry inside the agency’ and offers as proof a photograph of two mugs in mission control, standing at different distances from the monitor. The agency blames cable length. KerbalLeaks asks whose cable.",
                    "The Press Office insists there are no races at the agency. It has, however, ordered a second scoreboard ‘in case the first becomes one-sided’.",
                ],
                ["?prev_list|Earlier rounds: {prev_list}. The next, as every evening, depends on who gets further first.", "The next round, as every evening, depends on who gets further first."],
            ],
        },
    },
    # ---------------------------------------------------------- colony
    "colony": {
        "tier": "feature", "topics": ["colony", "settlement", "bureaucracy"], "institutions": ["surface"],
        "times": {
            "pl": [
                ["Biuro Dobrowolnej Kolonizacji: „{colony_ship}” na {colony_body_loc} „nie utknął, tylko się zadomowił”"],
                [
                    "?colony_issue|Gdy dziś startował statek „{ship}” (za sterami: {pilot}), redakcja zajrzała do kroniki pod inną nazwą. {colony_days} dni temu kronika zapisała lądowanie statku „{colony_ship}” na {colony_body_loc} (wydanie nr {colony_issue}). Od tamtej pory nie zapisała pod nim niczego.",
                    "Gdy dziś startował statek „{ship}” (za sterami: {pilot}), redakcja zajrzała do kroniki pod inną nazwą. {colony_days} dni temu kronika zapisała lądowanie statku „{colony_ship}” na {colony_body_loc}. Od tamtej pory nie zapisała pod nim niczego.",
                ],
                ["Nie wiemy, czy statek może wystartować ani czy nie zrobił tego bez telemetrii. Wiemy tylko, że nie mamy zapisu kolejnego startu. Na tym fakty się kończą, a zaczyna się Biuro Dobrowolnej Kolonizacji."],
                ["Biuro, powołane, jak twierdzi, „na długo przed jakąkolwiek potrzebą”, ogłosiło, że {colony_body} ma pierwszą stałą placówkę agencji. Dyrektorka Halina Osiadła wręczyła nam folder „{colony_body} – zostań na dłużej”. Słowo „powrót” występuje w nim raz: w przypisie, drobnym drukiem, w nawiasie."],
                ["– Nikt tu nikogo nie porzuca – podkreśla dyrektorka Osiadła. – Kolonizacja jest dobrowolna. Po prostu dobrowolność została wyrażona w chwili lądowania i trudno ją teraz wycofać."],
                ["Biuro przygotowało już kod pocztowy, herb i projekt pierwszej ulicy. Ulica nazywa się Powrotna. Biuro twierdzi, że to przypadek."],
                ["Gdy tylko kronika zapisze start spod tej nazwy, Biuro obiecuje komunikat o „zakończeniu pierwszego etapu osadnictwa”. Do tego czasu ogłasza rozpoczęcie drugiego."],
            ],
            "en": [
                ["Voluntary Colonisation Office: {colony_ship} on {colony_the_body} ‘is not stuck, it has settled in’"],
                [
                    "?colony_issue|As {pilot} sent {ship} up today, we checked the chronicle under another name. {colony_days} days ago it recorded {colony_ship} landing on {colony_the_body} (issue {colony_issue}). It has recorded nothing under that name since.",
                    "As {pilot} sent {ship} up today, we checked the chronicle under another name. {colony_days} days ago it recorded {colony_ship} landing on {colony_the_body}. It has recorded nothing under that name since.",
                ],
                ["We do not know whether the craft can take off, or whether it already has without telemetry. We know only that there is no record of another launch. That is where the facts end and the Voluntary Colonisation Office begins."],
                ["The office, founded, it says, ‘long before any need arose’, has announced the agency's first permanent settlement on {colony_the_body}. Director Hazel Settle handed us a brochure titled ‘{colony_body}: Stay a Little Longer’. The word ‘return’ appears once, in a footnote, in brackets."],
                ["‘Nobody is abandoning anybody,’ Director Settle insists. ‘Colonisation is voluntary. The volunteering simply happened at the moment of touchdown and is difficult to withdraw.’"],
                ["The office has already prepared a postcode, a coat of arms and plans for a first street. The street is called Homeward Lane. The office says that is a coincidence."],
                ["As soon as the chronicle records a launch under that name, the office promises a statement on ‘the completion of the first phase of settlement’. Until then it announces the start of the second."],
            ],
        },
    },
    "colony_end": {
        "tier": "feature", "topics": ["colony", "return", "bureaucracy"], "institutions": ["surface"],
        "times": {
            "pl": [
                ["Koniec pierwszego etapu osadnictwa. „{colony_ship}” wyprowadza się z {colony_body_gen}"],
                ["Kronika zapisała start statku „{colony_ship}” z {colony_body_gen}. Za sterami: {pilot}. Ostatnim wcześniejszym wpisem pod tą nazwą było lądowanie, po którym Biuro Dobrowolnej Kolonizacji ogłosiło powstanie stałej placówki ({prev_list})."],
                ["Biuro zgodnie z obietnicą ogłosiło „zakończenie pierwszego etapu osadnictwa”. Dyrektorka Halina Osiadła podkreśliła, że placówka nie została opuszczona, tylko „przeniesiona do stanu wspomnień”. Ulica Powrotna, jak przyznała, okazała się nazwą bardziej proroczą, niż Biuro planowało."],
                ["Kod pocztowy {colony_body_gen} zostaje w mocy na wypadek kolejnych osadników. Herb trafia do muzeum, a folder „zostań na dłużej” do działu reklamacji, gdzie zdążył już zebrać pierwsze uwagi."],
                ["– Każdy wyjazd to tylko przygotowanie do kolejnego przyjazdu – mówi dyrektorka Osiadła i pokazuje nam nowy folder. Ten nosi tytuł „Wróć szybciej, niż się spodziewasz”."],
                ["Gratulujemy pilotowi startu. Biuro Dobrowolnej Kolonizacji gratuluje mniej, ale za to dłużej."],
            ],
            "en": [
                ["First phase of settlement complete: {colony_ship} moves out of {colony_the_body}"],
                ["The chronicle records {colony_ship} taking off from {colony_the_body}, flown by {pilot}. The previous entry under that name was a landing, after which the Voluntary Colonisation Office declared a permanent settlement ({prev_list})."],
                ["As promised, the office announced ‘the completion of the first phase of settlement’. Director Hazel Settle stressed that the outpost had not been abandoned but ‘moved into a state of memory’. Homeward Lane, she conceded, had proved a more prophetic name than intended."],
                ["The postcode stays valid in case of further settlers. The coat of arms goes to the museum and the ‘Stay a Little Longer’ brochure to the complaints department, where it has already collected its first comments."],
                ["‘Every departure is only preparation for the next arrival,’ says Director Settle, showing us a new brochure. This one is called ‘Come Back Sooner Than You Think’."],
                ["Congratulations to the pilot on the launch. The Voluntary Colonisation Office congratulates less, but for longer."],
            ],
        },
    },
    # ---------------------------------------------------------- the joint mission
    "minmus_mission": {
        "tier": "special", "topics": ["congrats", "mission", "investigation"], "institutions": ["leaks"],
        "official": {
            "pl": [
                ["Minmus odhaczony po obu stronach konsoli"],
                ["Kronika potwierdza orbitę i lądowanie w ramach wspólnej wyprawy na Minmus. Ostatni etap zapisał statek „{ship}”, za sterami: {pilot}."],
                ["Plan rozdzielał zadania między pilotów. Dzięki temu tablica gotowości mogła mieć dwie kolumny i po raz pierwszy żadnej z nich nie trzeba było dopisywać kredą na ścianie."],
                ["Dział planowania przekaże zapiski kolejnej załodze, gdy tylko rozstrzygnie, do którego segregatora należy pusty kubek znaleziony między nimi."],
            ],
            "en": [
                ["Minmus checked off on both sides of the console"],
                ["The Chronicle confirms an orbit and a landing on the joint Minmus expedition. The final step was recorded by {ship}, flown by {pilot}."],
                ["The plan split the work between the pilots. Operations could finally use a two-column readiness board without chalking the second column onto the wall."],
                ["Planning will pass the notes to the next crew as soon as it decides which binder should contain the empty mug found between them."],
            ],
        },
        "times": {
            "pl": [
                ["Jedna orbita, jedno lądowanie. Minmus nie zgłosił uwag"],
                ["Agencja ukończyła wyprawę na Minmus, zaliczając orbitę i lądowanie. Etap domykający zapisał statek „{ship}”. Za sterami: {pilot}."],
                ["Redakcja miała gotową okładkę o niedopasowanych kalendarzach. Teraz prosi o jej zwrot z drukarni, najlepiej zanim ktokolwiek zdąży sprawdzić, ile kosztowała."],
                ["Obu pilotom gratulujemy. Dział księgowości prosimy o zachowanie tej informacji do najbliższego protokołu, bo drugi raz nam się to nie przytrafi."],
            ],
            "en": [
                ["One orbit, one landing. Minmus lodged no objection"],
                ["The agency completed its Minmus expedition with both an orbit and a landing. The last step was recorded by {ship}, with {pilot} at the controls."],
                ["Our cover about incompatible calendars is already at the printers. We are asking for it back before anyone has time to check what it cost."],
                ["Congratulations to both pilots. Accounts should keep this for the next set of minutes, as we may never say it twice."],
            ],
        },
    },
    "mission": {
        "tier": "special", "topics": ["congrats", "mission", "investigation"], "institutions": ["leaks"],
        "times": {
            "pl": [
                ["Obaj piloci na Munie. Dział śledczy odwołuje własną okładkę"],
                ["Lądowanie statku „{ship}” na Munie domyka wspólną misję. Za sterami: {pilot}. W kronice są teraz lądowania obu pilotów w tej misji: najpierw {other_pilot}, teraz {pilot}."],
                ["?hard_n|Dla porządku: lądowanie, które domknęło misję, zmierzono na {touchdown} m/s. To twarde lądowanie i Kerbin Insurance Group już je odnotowała. My odnotowujemy, że odnotowała, a misję i tak uznajemy za zakończoną."],
                ["Mieliśmy przygotowany przeciek, zdjęcie pustego krzesła i tytuł sugerujący, że cały program rozbije się o dwa osobne kalendarze. Okładka trafiła do szuflady z napisem „Obalone przed drukiem”. Szuflada jest pojemna, ale dziś pierwszy raz otwierała się z hukiem."],
                ["Biuro Prasowe zapytało, czy może ogłosić sukces w naszym imieniu. Odmówiliśmy dla zasady, po czym napisaliśmy dokładnie to samo. Dwa lądowania to dwa lądowania, niezależnie od tego, po której stronie biurka się siedzi."],
                ["KerbalLeaks, który od tygodnia zapowiadał „wielki rozłam”, opublikował sprostowanie. Rozłam okazał się szczeliną w podłodze hali, którą Dział Inżynierii zakleił jeszcze przed startem."],
                ["Dział śledczy gratuluje. Szukaliśmy przypisu, który pozwoliłby złagodzić tę ocenę. Tym razem przypisu nie znaleźliśmy."],
            ],
            "en": [
                ["Both PATO pilots on the Mun. Our investigations desk pulls its own cover"],
                ["{ship}, flown by {pilot}, has completed the joint Mun mission with its landing. The chronicle now holds a landing by each pilot on this mission: first {other_pilot}, now {pilot}."],
                ["?hard_n|For the record, the landing that completed the mission was measured at {touchdown} m/s. That is a hard landing, and Kerbin Insurance Group has already noted it. We note that it noted it, and count the mission complete all the same."],
                ["We had a leaked memo, a photo of an empty chair and a headline about a space programme undone by two calendars. All three are now in a drawer marked ‘Disproved Before Publication’. The drawer is roomy, but today it slammed shut for the first time."],
                ["The press office offered to announce the success on our behalf. We declined on principle and then wrote exactly the same thing. Two landings are two landings, whichever side of the desk you sit on."],
                ["KerbalLeaks, which had promised a ‘great rift’ all week, has issued a correction. The rift was a crack in the hangar floor, taped over by Engineering before launch."],
                ["Congratulations from the investigations desk. We looked for a footnote to qualify that statement. There wasn't one."],
            ],
        },
        "official": {
            "pl": [
                ["Wspólna misja na Munie zakończona. Na tablicy mieszczą się oba nazwiska"],
                ["Statek „{ship}” wylądował na Munie i domknął wspólną misję. Za sterami: {pilot}. Kronika potwierdza lądowania obu pilotów: {other_pilot} i {pilot}."],
                ["?hard_n|Biuro Prasowe dodaje, że lądowanie domykające misję zmierzono na {touchdown} m/s. Dyrekcja uznaje je za twarde, ale zaliczone, a Dział Inżynierii prosi, żeby następne było tylko zaliczone."],
                ["Na tablicy w hali było dotąd jedno miejsce na nazwisko. Dział Zakupów chciał rozwiązać sprawę dodatkową kreską, ale Dział Inżynierii uznał, że po dwóch lądowaniach agencję stać na dwa kawałki papieru."],
                ["Biuro Prasowe chciało ułożyć nazwiska według zasług. Poproszono je o kolejność z kroniki. Zaoszczędziło to naradę i pozwoliło powiesić tablicę przed końcem zmiany."],
                ["Dziękujemy obu pilotom. Na tablicy zostawiliśmy miejsce na następną misję."],
            ],
            "en": [
                ["Joint Mun mission complete. The board has room for both names"],
                ["{ship}, flown by {pilot}, landed on the Mun and completed the joint mission. The chronicle confirms landings by both pilots: {other_pilot} and {pilot}."],
                ["?hard_n|The Press Office adds that the landing that completed the mission was measured at {touchdown} m/s. The board rates it hard but valid; Engineering asks that the next one be merely valid."],
                ["The board in the hangar had space for one name. Procurement offered to draw a second line. Engineering argued that after two landings the agency could stretch to two pieces of paper."],
                ["The press office wanted the names sorted by merit. It was asked for the chronicle's order instead. That saved a meeting and got the board on the wall before the end of the shift."],
                ["Our thanks to both pilots. We left room on the board for the next mission."],
            ],
        },
        "ad": {
            "official": {
                "pl": ["PATO TRAVEL · MUN ALL INCLUSIVE", "Byliśmy tam. Dwa razy. Teraz kolej na Ciebie. Zakwaterowanie w lądowniku o standardzie „stoi”. Spacer z przewodnikiem, który jest na Kerbinie i prowadzi przez radio. Powrót w pakiecie Premium. W pakiecie Standard powrót jest „mile widziany”. Oferta nawiązuje do prawdziwych lądowań na Munie zapisanych w kronice. Wszystko inne jest reklamą."],
                "en": ["PATO TRAVEL · MUN ALL INCLUSIVE", "We've been. Twice. Now it's your turn. Lodging in a lander rated ‘upright’. Guided walks with a guide who stays on Kerbin and leads by radio. Return trip included in Premium; in Standard, returning is ‘encouraged’. This offer refers to real Mun landings in the chronicle. Everything else is advertising."],
            },
        },
        "ad_topics": ["travel", "tourism", "ads"],
    },
    # ---------------------------------------------------------- record soft landing
    "record_soft": {
        "tier": "feature", "angle": "office_procedure", "topics": ["record", "regulation"], "institutions": ["oversight"],
        "official": {
            "pl": [
                ["Dyrekcja: {touchdown} m/s obowiązkowe dla wszystkich lądowań na {body_loc}, ze skutkiem natychmiastowym"],
                ["Statek „{ship}” usiadł na {body_loc} z prędkością {touchdown} m/s według pomiaru. Za sterami: {pilot}. To najłagodniejsze lądowanie na tym ciele w kronice. Poprzedni rekord wynosił {record_prev} m/s."],
                ["Dyrekcja zareagowała w sposób, w jaki reaguje na każdy sukces: zarządzeniem. Od dziś {touchdown} m/s jest obowiązkową prędkością przyziemienia na {body_loc} dla wszystkich statków agencji. Odchylenia należy zgłaszać na piśmie przed lądowaniem."],
                ["Rada Nadzoru Lotów zapytała, jak pilot ma zgłosić odchylenie, którego jeszcze nie ma. Dyrekcja odpowiedziała, że od tego są prognozy. Dział Prognoz odpowiedział, że od tego jest Dyrekcja. Sprawa krąży między piętrami i według windy, która ją wozi, nabiera prędkości."],
                ["?insurance_part|Kerbin Insurance Group przyjęła zarządzenie z entuzjazmem i poprosiła o rozszerzenie go na wszystkie ciała niebieskie, „ze szczególnym uwzględnieniem klientów objętych klauzulą ósmą”."],
                ["Gratulacje dla pilota. Zarządzenie obowiązuje do następnego rekordu. Wtedy Dyrekcja wyda nowe, łagodniejsze."],
            ],
            "en": [
                ["Board makes {touchdown} m/s mandatory for all landings on {the_body}, effective immediately"],
                ["{ship}, flown by {pilot}, touched down on {the_body} at a measured {touchdown} m/s, the gentlest landing there on record. The previous record was {record_prev} m/s."],
                ["The board responded as it responds to every success: with a regulation. From today {touchdown} m/s is the mandatory touchdown speed on {the_body} for all agency craft. Deviations must be reported in writing before landing."],
                ["The Flight Oversight Board asked how a pilot is supposed to report a deviation that has not happened yet. The board said that is what forecasts are for. Forecasting said that is what the board is for. The matter is now travelling between floors and, according to the lift carrying it, picking up speed."],
                ["?insurance_part|Kerbin Insurance Group welcomed the regulation and asked for it to be extended to all bodies, ‘with particular regard to customers covered by clause 8’."],
                ["Congratulations to the pilot. The regulation stands until the next record, when the board will issue a gentler one."],
            ],
        },
    },
    # ---------------------------------------------------------- a pilot's first orbit

    "orbit_debut": {
        "tier": "feature", "topics": ["first", "orbit"], "institutions": ["press"],
        "official": {
            "pl": [
                ["„{ship}” zapisuje pierwszą orbitę agencji"],
                ["?alt_km|{pilot} wprowadził statek „{ship}” na orbitę Kerbinu. To pierwsza orbita Kerbinu w kronice PATO. W chwili potwierdzenia statek był {alt_km} km nad powierzchnią.",
                 "?alt_unknown|{pilot} wprowadził statek „{ship}” na orbitę Kerbinu. To pierwsza taka orbita w kronice PATO."],
                ["Po potwierdzeniu orbity Biuro Prasowe odwołało próbę generalną. Była wpisana na jutro."],
            ],
            "en": [
                ["{ship} records the agency’s first Kerbin orbit"],
                ["?alt_km|{pilot} took {ship} into Kerbin orbit, the first on the agency’s record. The craft was {alt_km} km above the surface at confirmation.",
                 "?alt_unknown|{pilot} took {ship} into Kerbin orbit, the first on the agency’s record."],
                ["Once the orbit was confirmed, the Press Office cancelled the dress rehearsal. It was booked for tomorrow."],
            ],
        },
        "times": {
            "pl": [
                ["„{ship}” jednak nie leci prosto"],
                ["Kronika potwierdza pierwszą orbitę Kerbinu w historii agencji. Za sterami statku „{ship}”: {pilot}."],
                ["Na konferencji pokazano wykres w kształcie koła. To pierwszy raz, kiedy agencja zatoczyła koło i mogła słusznie nazwać to postępem."],
            ],
            "en": [
                ["{ship} has stopped going in a straight line"],
                ["The chronicle confirms the agency’s first Kerbin orbit. {pilot} was flying {ship}."],
                ["The briefing showed a chart in the shape of a circle. It was the first time the agency went round in circles and had every right to call it progress."],
            ],
        },
    },
    "orbit_followup": {
        "tier": "feature", "topics": ["first", "orbit"], "institutions": ["press"],
        "official": {
            "pl": [
                ["PATO ma już dwóch pilotów z orbitą Kerbinu w Kronice"],
                ["„{ship}” osiągnął orbitę Kerbinu. Za sterami: {pilot}. To pierwsza potwierdzona orbita tego pilota."],
                ["Dyżurny zdjął z tablicy kartkę „powtórzyć”. Dział Szkoleń natychmiast zabrał ją do gabloty."],
            ],
            "en": [
                ["Both PATO pilots now have a Kerbin orbit on record"],
                ["{pilot} recorded a first Kerbin orbit aboard {ship}."],
                ["The shift lead took the ‘repeat’ note off the board. Training immediately put it in a display case."],
            ],
        },
        "times": {
            "pl": [
                ["Drugi podpis pod orbitą Kerbinu. Tym razem: {pilot}"],
                ["?alt_km|„{ship}” był {alt_km} km nad powierzchnią Kerbinu, gdy potwierdzono pierwszą orbitę tego pilota. To wysokość z odczytu w tym momencie.",
                 "?alt_unknown|Kronika potwierdza pierwszą orbitę Kerbinu dla pilota {pilot}. Lot odbył się statkiem „{ship}”."],
                ["Rzeczniczka chciała ogłosić pełną wymienność załóg. Pilotom dano po jednym komplecie kluczy. Dział Techniczny prosi o podpisanie ich przed następnym lotem."],
            ],
            "en": [
                ["A second signature on Kerbin orbit, this time from {pilot}"],
                ["?alt_km|{ship} was {alt_km} km above Kerbin at confirmation of this pilot’s first orbit. That is the altitude at the moment of the reading.",
                 "?alt_unknown|The chronicle confirms a first Kerbin orbit for {pilot}, flying {ship}."],
                ["The spokesperson wanted to announce fully interchangeable crews. Each pilot received a set of keys. Engineering asks that they be labelled before the next flight."],
            ],
        },
    },
    # ---------------------------------------------------------- achievements
    "badge": {
        "tier": "news", "topics": ["achievement", "ceremony", "congrats"], "institutions": ["press"],
        "official": {
            "pl": [
                [
                    "Kapituła Odznaczeń zbiera się w trybie pilnym. Nowe osiągnięcie: „{badge_name}”",
                    "„{badge_name}”. Dyrekcja wręcza odznakę, zanim ktoś zdążył przygotować przemówienie",
                ],
                [
                    "?badge_agency|Lot statku „{ship}” (za sterami: {pilot}) odblokował osiągnięcie agencji „{badge_name}” ({badge_desc}). Kronika liczy to od dnia, w którym PATO zaczęło prowadzić osiągnięcia, i ani dnia wcześniej.",
                    "Lot statku „{ship}” odblokował osiągnięcie „{badge_name}” ({badge_desc}). Za sterami: {pilot}. Kronika liczy to od dnia, w którym PATO zaczęło prowadzić osiągnięcia, i ani dnia wcześniej.",
                ],
                [
                    "Kapituła Odznaczeń zebrała się w ciągu kwadransa, co jest jej rekordem. Poprzedni rekord padł przy wyborze koloru wstążki i wynosił trzy tygodnie. Tym razem wstążka była gotowa wcześniej, bo Kapituła przezornie zamówiła ją z zapasem.",
                    "Odznakę wręczono w hali montażowej, przy dźwiękach syreny przeciwpożarowej, którą Dział Techniczny pomylił z fanfarą. Nikt nie wyszedł z sali, co Kapituła uznała za dowód powagi chwili, a Dział BHP za temat na osobne zebranie.",
                    "Kapituła długo spierała się o kształt odznaki. Dział Marketingu chciał kaczkę, Dział Inżynierii trójkąt, a Dział Finansów cokolwiek, co da się zrobić z resztek poprzedniej odznaki. Wygrały finanse. Odznaka ma kształt kaczki zrobionej z trójkąta.",
                ],
                [
                    "?other_recent|Kapituła odnotowała, że w ostatnich godzinach latał też drugi pilot, {other_pilot}, i od razu zamówiła drugą wstążkę. Zgodnie z regulaminem odznaki są przyznawane według kroniki, nie według sympatii, ale wstążka na zapas nikomu jeszcze nie zaszkodziła.",
                    "Dział Kadr wpisał osiągnięcie do akt. Dział Zakupów wpisał do akt wstążkę. Dział Archiwum wpisał do akt to, że oba działy coś wpisały, i na tym etapie ceremonia uznana została za zakończoną.",
                ],
                ["Gratulacje. Kolejna odznaka czeka w katalogu i, jak zapewnia Kapituła, nie ucieknie. Kapituła sprawdziła."],
            ],
            "en": [
                [
                    "Honours Committee holds an emergency sitting. New achievement: ‘{badge_name}’",
                    "‘{badge_name}’: the board hands out a badge before anyone could write a speech",
                ],
                [
                    "?badge_agency|The flight of {ship} (flown by {pilot}) has unlocked the agency achievement ‘{badge_name}’ ({badge_desc}). The chronicle counts it from the day PATO started keeping achievements and not a day earlier.",
                    "The flight of {ship} has unlocked the achievement ‘{badge_name}’ for {pilot} ({badge_desc}). The chronicle counts it from the day PATO started keeping achievements and not a day earlier.",
                ],
                [
                    "The Honours Committee convened within fifteen minutes, a record. The previous one was set when choosing the ribbon colour and stood at three weeks. This time the ribbon was ready in advance; the committee had wisely ordered spares.",
                    "The badge was presented in the assembly hall to the sound of a fire alarm that Facilities mistook for a fanfare. Nobody left the room, which the committee took as a sign of the gravity of the moment and Health and Safety as a subject for a separate meeting.",
                    "The committee argued at length about the badge's shape. Marketing wanted a duck, Engineering a triangle, Finance anything that could be made from leftovers of the previous badge. Finance won. The badge is a duck made of a triangle.",
                ],
                [
                    "?other_recent|The committee noted that {other_pilot} also flew in the last few hours and immediately ordered a second ribbon. Badges are awarded by the chronicle, not by sympathy, but a spare ribbon never hurt anyone.",
                    "HR filed the achievement. Procurement filed the ribbon. Archives filed the fact that both had filed something, at which point the ceremony was declared complete.",
                ],
                ["Congratulations. The next badge is waiting in the catalogue and, the committee assures us, is not going anywhere. The committee checked."],
            ],
        },
        "times": {
            "pl": [
                ["„{badge_name}” przyznane. Sprawdziliśmy, czy kronika nie przesadza"],
                [
                    "?badge_agency|Agencja ma nowe osiągnięcie: „{badge_name}” ({badge_desc}). Odblokował je lot statku „{ship}”, za sterami: {pilot}.",
                    "Nowe osiągnięcie na koncie, którego właścicielem jest {pilot}: „{badge_name}” ({badge_desc}). Odblokował je lot statku „{ship}”.",
                ],
                ["Redakcja zrobiła to, co robi zawsze, gdy agencja coś świętuje: poszukała haczyka. Odznaki liczą się dopiero od dnia, w którym PATO zaczęło je prowadzić, więc nic, co działo się wcześniej, nie mogło tu pomóc. Haczyka nie znaleźliśmy. Znaleźliśmy za to wstążkę zamówioną z zapasem."],
                [
                    "?pilot_launches_many|Dla porządku: w karcie lotów tego pilota jest łącznie {pilot_launches}. Kapituła Odznaczeń twierdzi, że to „solidna podstawa”. My twierdzimy, że to po prostu liczba, ale przyznajemy, że solidna.",
                ],
                ["Kapituła zapowiada, że do katalogu dopisze wkrótce nowe pozycje. Prosimy, żeby choć jedna nagradzała redakcję za czujność. Kapituła odpowiada, że redakcja nie jest pilotem, i ma rację."],
            ],
            "en": [
                ["‘{badge_name}’ awarded. We checked whether the chronicle was exaggerating"],
                [
                    "?badge_agency|The agency has a new achievement, ‘{badge_name}’ ({badge_desc}), unlocked by the flight of {ship} with {pilot} at the controls.",
                    "{pilot} has a new achievement, ‘{badge_name}’ ({badge_desc}), unlocked by the flight of {ship}.",
                ],
                ["We did what we always do when the agency celebrates: we looked for the catch. Achievements count only from the day PATO started keeping them, so nothing from before could have helped. We found no catch. We did find a ribbon ordered with spares."],
                ["?pilot_launches_many|For the record, this pilot's log holds {pilot_launches} in total. The Honours Committee calls that ‘a solid foundation’. We call it a number, but admit it is a solid one."],
                ["The committee plans to add new entries to the catalogue. We asked that one reward the press for vigilance. The committee replied that the press is not a pilot, which is fair."],
            ],
        },
    },
    "accountant": {
        "tier": "feature", "angle": "office_ledger", "topics": ["accounting", "insurance", "resignation"], "institutions": ["insurer"],
        "times": {
            "pl": [
                ["Księgowy agencji złożył wypowiedzenie. Powód: „pięć twardych lądowań i ani jednej rubryki na szóste”"],
                ["Lot statku „{ship}” odblokował ukryte osiągnięcie „{badge_name}” ({badge_desc}). Za sterami: {pilot}. Kronika liczy to od dnia, w którym PATO zaczęło prowadzić osiągnięcia, i ani dnia wcześniej."],
                ["Nazwa osiągnięcia okazała się proroctwem. Główny księgowy PATO, Feliks Saldo, złożył dziś rano wypowiedzenie na trzech stronach. Pierwsza zawiera podziękowania. Druga tabelę. Trzecia samo słowo „dość”, podkreślone dwa razy, raz na czerwono."],
                ["„Zestawienie kosztów lądowań prowadziłem w zeszycie w kratkę – pisze księgowy. – Zeszyt się skończył. Zamówiłem nowy. Nowy też się skończył, zanim przyszedł”."],
                [
                    "?insurance_part|Kerbin Insurance Group, która opisuje tego pilota w kolejnych częściach swojej afery, natychmiast złożyła księgowemu ofertę pracy. Agencja nazywa to wrogim przejęciem. Księgowy nazywa to awansem.",
                    "Kerbin Insurance Group natychmiast złożyła księgowemu ofertę pracy w dziale szkód. Agencja nazywa to wrogim przejęciem. Księgowy nazywa to awansem i zapewnia, że teczki zna już na pamięć.",
                ],
                ["Agencja szuka następcy. W ogłoszeniu wymaga „odporności na wstrząsy” i zapewnia, że chodzi wyłącznie o wstrząsy finansowe."],
            ],
            "en": [
                ["The agency's accountant resigns: ‘five hard landings and not one column left for a sixth’"],
                ["The flight of {ship}, flown by {pilot}, has unlocked the hidden achievement ‘{badge_name}’ ({badge_desc}). The chronicle counts it from the day PATO started keeping achievements and not a day earlier."],
                ["The achievement's name turned out to be a prophecy. PATO's chief accountant, Felix Balance, handed in a three-page resignation this morning. Page one says thank you. Page two is a table. Page three is the single word ‘enough’, underlined twice, once in red."],
                ["‘I kept the landing costs in a squared exercise book,’ he writes. ‘The book ran out. I ordered a new one. The new one ran out before it arrived.’"],
                [
                    "?insurance_part|Kerbin Insurance Group, which has been reporting on this pilot in successive parts of its affair, offered the accountant a job at once. The agency calls it a hostile takeover. The accountant calls it a promotion.",
                    "Kerbin Insurance Group offered the accountant a job in Claims at once. The agency calls it a hostile takeover. The accountant calls it a promotion and says he already knows the folders by heart.",
                ],
                ["The agency is looking for a successor. The advertisement asks for ‘resilience to impacts’ and stresses that it means financial ones only."],
            ],
        },
        "official": {
            "pl": [
                ["Komunikat Działu Kadr: zmiana na stanowisku głównego księgowego"],
                ["Lot statku „{ship}” odblokował osiągnięcie „{badge_name}” ({badge_desc}). Za sterami: {pilot}."],
                ["Dział Kadr informuje, że główny księgowy Feliks Saldo postanowił rozwijać karierę poza agencją. Agencja dziękuje mu za lata pracy i za tabelę, której nikt inny nie umiał otworzyć."],
                ["Do czasu zatrudnienia następcy koszty lądowań będzie liczyć Dział Inżynierii. Zapowiada, że zrobi to metodą liniową: każde kolejne lądowanie będzie droższe od poprzedniego o dokładnie jeden."],
                ["Gratulujemy pilotowi odznaki. Agencja przypomina, że osiągnięcia są po to, żeby je zdobywać, a nie po to, żeby czytali je księgowi."],
            ],
            "en": [
                ["HR announcement: a change of chief accountant"],
                ["The flight of {ship}, flown by {pilot}, has unlocked the achievement ‘{badge_name}’ ({badge_desc})."],
                ["HR announces that chief accountant Felix Balance has decided to pursue his career outside the agency. We thank him for his years of service and for the spreadsheet nobody else could open."],
                ["Until a successor is found, Engineering will keep the landing costs, using its linear method: each landing will cost exactly one more than the last."],
                ["Congratulations to the pilot on the badge. Achievements, the agency reminds staff, are there to be earned, not to be read by accountants."],
            ],
        },
    },
    "union_night": {
        "tier": "feature", "topics": ["union", "night", "labour"], "institutions": ["press"],
        "format": {"times": "interview"},
        "times": {
            "pl": [
                ["„Nikt nie pytał rakiet, czy chcą pracować po północy”. Związek Zawodowy Kerbonautów o odznace „{badge_name}”"],
                ["Start statku „{ship}” odblokował osiągnięcie „{badge_name}” ({badge_desc}). Za sterami: {pilot}. Kronika zapisała godzinę startu, a Związek Zawodowy Kerbonautów zapisał ją sobie jeszcze dokładniej."],
                ["– Nie mamy nic do pilota – zastrzega przewodniczący Zenon Nieważki. – Pilot ma prawo latać, kiedy chce. Pytamy o prawa rakiety. Rakieta przychodzi na zmianę, nie wie, która jest godzina, i nikt jej nie płaci dodatku nocnego."],
                ["– Czy rakiety w ogóle mogą należeć do związku?\n– Na razie mamy w związku trzy rakiety i jeden lądownik. Lądownik dołączył po incydencie, o którym nie wolno nam mówić, bo nie było go w kronice."],
                ["– Czego się domagacie?\n– Dodatku za pracę w nocy, przerwy na kawę między stopniami i prawa do odmowy wykonania manewru przed świtem. Zarząd odpowiada, że przerwa między stopniami nazywa się separacja i jest wliczona w cenę."],
                ["Agencja odpowiedziała związkowi, że nocne starty są dobrowolne. Związek odpowiedział, że rakieta podpisała zgodę, ale długopisem pilota. Negocjacje trwają i, jak wszystko w tej sprawie, przeciągają się do późna."],
            ],
            "en": [
                ["‘Nobody asked the rockets whether they wanted to work past midnight.’ The Kerbonaut Union on ‘{badge_name}’"],
                ["The launch of {ship}, flown by {pilot}, has unlocked the achievement ‘{badge_name}’ ({badge_desc}). The chronicle recorded the launch time; the Kerbonaut Union recorded it even more carefully."],
                ["‘We have nothing against the pilot,’ says union chair Zeno Weightless. ‘Pilots may fly when they like. We are asking about the rocket's rights. The rocket turns up for its shift, has no idea what time it is, and nobody pays it a night allowance.’"],
                ["Can rockets even join a union?\nWe currently have three rockets and a lander. The lander joined after an incident we are not allowed to discuss, because it was never in the chronicle."],
                ["What are your demands?\nA night allowance, a coffee break between stages, and the right to refuse a manoeuvre before dawn. Management says the break between stages is called separation and is included in the price."],
                ["The agency told the union that night launches are voluntary. The union replied that the rocket signed the consent form, but with the pilot's pen. Talks continue and, like everything in this affair, are running late."],
            ],
        },
    },
    "hammer": {
        "tier": "feature", "topics": ["engineering", "achievement", "versions"], "institutions": ["spread"],
        "times": {
            "pl": [
                ["„{badge_name}”. Dział Inżynierii: każda wersja jest lepsza od poprzedniej o dokładnie jeden"],
                [
                    "?badge_agency|Start statku „{ship}” (za sterami: {pilot}) odblokował osiągnięcie agencji „{badge_name}” ({badge_desc}). Kronika liczy starty od dnia, w którym zaczęła prowadzić osiągnięcia.",
                    "Start statku „{ship}” odblokował osiągnięcie „{badge_name}” ({badge_desc}). Za sterami: {pilot}. W całej karcie lotów tego pilota jest {pilot_launches}.",
                ],
                ["Dział Inżynierii przyjął tę liczbę jako potwierdzenie swojej metody. Metoda polega na tym, że każdy kolejny start jest lepszy od poprzedniego dokładnie o jeden. Inżynier Wacław Taśma nazywa to „postępem liniowym” i pokazuje wykres, na którym linia rośnie równo, bo oś pozioma to numer startu."],
                ["– Krytycy mówią, że to nie jest postęp, tylko liczenie – mówi inż. Taśma. – Odpowiadam, że liczenie jest podstawą postępu. Najpierw liczysz, potem budujesz, potem znowu liczysz. W tym trzecim kroku jesteśmy najlepsi w branży."],
                ["Minmus Petroleum przesłała gratulacje i fakturę w jednej kopercie. Księgowość agencji twierdzi, że gratulacje były w tej kopercie najdroższe."],
                ["Dział Inżynierii zapowiada wersję następną, lepszą o jeden. Kapituła Odznaczeń zapowiada odznakę następną, większą o jeden rząd. Wszystkie strony są zgodne, że to się jakoś uzbiera."],
            ],
            "en": [
                ["‘{badge_name}’: Engineering says each version is better than the last by exactly one"],
                [
                    "?badge_agency|The launch of {ship} (flown by {pilot}) has unlocked the agency achievement ‘{badge_name}’ ({badge_desc}). The chronicle counts launches from the day it began keeping achievements.",
                    "The launch of {ship} has unlocked the achievement ‘{badge_name}’ for {pilot} ({badge_desc}). This pilot's log now holds {pilot_launches}.",
                ],
                ["Engineering welcomed the figure as proof of its method, under which every launch is better than the last by exactly one. Engineer Walter Tape calls it ‘linear progress’ and shows a chart on which the line rises perfectly evenly, because the horizontal axis is the launch number."],
                ["‘Critics say this is not progress, it is counting,’ says Tape. ‘I say counting is the basis of progress. First you count, then you build, then you count again. At that third step we lead the industry.’"],
                ["Minmus Petroleum sent its congratulations and an invoice in the same envelope. Accounts says the congratulations were the most expensive item in it."],
                ["Engineering announces the next version, better by one. The Honours Committee announces the next badge, bigger by one row of ribbon. All sides agree it will add up somehow."],
            ],
        },
    },
    # ---------------------------------------------------------- the press conference after a return
    "conference": {
        "tier": "feature", "topics": ["presser", "spokesperson", "splashdown"], "institutions": ["press", "marine"],
        "format": {"times": "press_conference"},
        "times": {
            "pl": [
                ["Zapis konferencji prasowej po wodowaniu. Publikujemy w całości, bo nie potrafiliśmy wybrać"],
                [
                    "?touchdown|Rzeczniczka PATO Grażyna Pułap otworzyła konferencję tuż po wodowaniu statku „{ship}”, który wrócił z orbity. Za sterami: {pilot}. Pomiar prędkości przy wodowaniu: {touchdown} m/s.",
                    "?touchdown_unmeasured|Rzeczniczka PATO Grażyna Pułap otworzyła konferencję tuż po wodowaniu statku „{ship}”, który wrócił z orbity. Za sterami: {pilot}. Prędkości przy wodowaniu nie zmierzono.",
                ],
                ["KERBIN TIMES: Czy statek został odzyskany?\nPUŁAP: Statek pozostaje w stanie pełnej dostępności dla oceanu.\nKERBIN TIMES: Czyli nie wiadomo.\nPUŁAP: Wiadomo, gdzie jest. Jest w oceanie. Ocean jest bardzo dobrze zlokalizowany."],
                [
                    "?touchdown|RADIO WYRZUTNIA: Z jaką prędkością statek uderzył w wodę?\nPUŁAP: Nie uderzył, tylko się spotkał. Spotkanie odbyło się przy {touchdown} m/s, co pozwala nam mówić o rozmowie na partnerskich warunkach.",
                    "?touchdown_unmeasured|RADIO WYRZUTNIA: Z jaką prędkością statek uderzył w wodę?\nPUŁAP: Nie uderzył, tylko się spotkał. Prędkości nie zmierzono, co pozwala nam zachować wobec niej pełen szacunek.",
                ],
                ["GAZETA HANGAROWA: Czy agencja ma okręt do odzysku?\nPUŁAP: Agencja ma Morski Oddział Odzysku, który ma banderę, czapki i bardzo dużo entuzjazmu. Okręt jest w fazie koncepcyjnej. Do czasu jego zbudowania Oddział odzyskuje statki wzrokiem."],
                ["KERBIN TIMES: Ostatnie pytanie. Czy statek pływa?\nPUŁAP: Każdy statek pływa. Pytanie brzmi, jak długo, i to pytanie przekazuję oceanowi."],
                ["Konferencja zakończyła się, gdy rzeczniczka zauważyła, że pytania zaczynają się powtarzać, a odpowiedzi nie. Kronika nie potwierdza odzysku statku i my też go nie potwierdzamy."],
            ],
            "en": [
                ["Transcript of the post-splashdown press conference. We print it in full because we could not choose"],
                [
                    "?touchdown|PATO spokeswoman Grace Ceiling opened the briefing shortly after {ship} splashed down on its way back from orbit, flown by {pilot}. Measured speed at splashdown: {touchdown} m/s.",
                    "?touchdown_unmeasured|PATO spokeswoman Grace Ceiling opened the briefing shortly after {ship} splashed down on its way back from orbit, flown by {pilot}. The speed at splashdown was not measured.",
                ],
                ["KERBIN TIMES: Has the craft been recovered?\nCEILING: The craft remains fully available to the ocean.\nKERBIN TIMES: So you don't know.\nCEILING: We know where it is. It is in the ocean. The ocean is extremely well located."],
                [
                    "?touchdown|LAUNCHPAD RADIO: How fast did it hit the water?\nCEILING: It didn't hit. It met. The meeting took place at {touchdown} m/s, which allows us to speak of talks between equals.",
                    "?touchdown_unmeasured|LAUNCHPAD RADIO: How fast did it hit the water?\nCEILING: It didn't hit. It met. The speed was not measured, which lets us treat it with complete respect.",
                ],
                ["HANGAR GAZETTE: Does the agency have a recovery ship?\nCEILING: The agency has a Naval Recovery Unit with a flag, caps and a great deal of enthusiasm. The ship is at the concept stage. Until it is built, the unit recovers vessels by eye."],
                ["KERBIN TIMES: Last question. Does it float?\nCEILING: Every vessel floats. The question is for how long, and I refer that question to the ocean."],
                ["The briefing ended when the spokeswoman noticed that the questions were starting to repeat and the answers were not. The chronicle does not confirm recovery of the craft, and neither do we."],
            ],
        },
    },
}
