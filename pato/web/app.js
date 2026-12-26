"use strict";
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";

/* ---------- language ---------- */
// Every visible string lives here in both languages. A function takes the values it needs.
const theBody = (body) => (body === "Mun" ? "the Mun" : body);
const L = {
  contractLayer: ["Orbity kontraktów", "Contract orbits"],
  contractSelect: ["Śledzony kontrakt", "Tracked contract"],
  contractChoose: ["Wybierz aktywny kontrakt", "Select an active contract"],
  contractFocus: ["Pokaż orbitę celu", "Show target orbit"],
  contractEmpty: ["Pilot nie ma aktywnych kontraktów z orbitą docelową.", "This pilot has no active contracts with a target orbit."],
  contractUnavailable: ["Czekam na dane kontraktów z gry tego pilota.", "Waiting for contract data from this pilot’s game."],
  contractDifferentBody: [(body) => `Żeby porównać orbity, statek musi być przy ciele ${body}.`, (body) => `To compare orbits, the craft needs to be at ${theBody(body)}.`],
  contractNoComparison: ["Porównanie pojawi się po odebraniu elementów orbity statku.", "Comparison appears once the craft’s orbital data arrives."],
  contractGoal: ["Orbita docelowa", "Target orbit"],
  contractLive: ["Orbita statku", "Craft orbit"],
  contractApsisHigh: ["Apoapsis", "Apoapsis"],
  contractApsisLow: ["Periapsis", "Periapsis"],
  contractInc: ["Nachylenie", "Inclination"],
  contractPlane: ["Kąt między płaszczyznami orbit", "Angle between orbital planes"],
  contractDelta: ["Cel minus odczyt", "Target minus reading"],
  contractGameConfirms: ["Zaliczenie kontraktu potwierdza KSP.", "KSP confirms contract completion."],
  expeditionCover: ["Pierwsza wyprawa na Mun", "First expedition to the Mun"],
  pilotStatsTitle: ["Statystyki pilotów", "Pilot statistics"],
  craftLineage: ["Rodziny statków", "Craft families"],
  craftPlan: ["Plan z projektu", "Plan from the craft"],
  craftGuess: ["Rodzina wg nazwy", "Family inferred from name"],
  craftFrom: ["Na bazie", "Based on"],
  craftNumbering: ["Gałąź wg numeracji", "Branch inferred from numbering"],
  craftTrial: ["Tylko cofnięte próby", "Reverted attempts only"],
  craftEmpty: ["Rodziny pojawią się po zapisaniu lotów odpowiednich wersji.", "Families appear when their versions have recorded flights."],
  craftPending: ["Wczytywanie rodzin statków…", "Loading craft families…"],
  craftError: ["Nie udało się wczytać. Zamknij i otwórz panel ponownie.", "Could not load craft families. Reopen this panel to retry."],
  pilotStatsPeriod: ["Zakres", "Period"],
  pilotStatsSession: ["Ostatnia sesja", "Latest session"],
  pilotStatsWeek: ["Ostatnie 7 dni", "Last 7 days"],
  pilotStatsMonth: ["Ostatnie 30 dni", "Last 30 days"],
  pilotStatsCareer: ["Cała kronika kariery", "Entire career archive"],
  pilotStatsRefresh: ["Odśwież", "Refresh"],
  pilotStatsNote: ["Zachowane zdarzenia z Kroniki. Starsze wpisy bez rozpoznanego trybu są liczone jak w Kronice. Cofnięte próby pokazujemy osobno.", "Kept Chronicle events. Older entries without a game mode follow the Chronicle rules. Reverted attempts are listed separately."],
  pilotStatsNoData: ["W tym zakresie nie ma jeszcze danych o lotach.", "No flight records in this period yet."],
  pilotStatsLoading: ["Wczytywanie statystyk…", "Loading statistics…"],
  pilotStatsError: ["Nie udało się wczytać statystyk. Spróbuj odświeżyć.", "Could not load statistics. Try refreshing."],
  pilotStatsMeasure: ["Statystyka", "Statistic"],
  pilotStatsLaunches: ["Starty", "Launches"],
  pilotStatsOrbits: ["Wejścia na orbitę", "Orbit insertions"],
  pilotStatsLandings: ["Lądowania na lądzie", "Landings on land"],
  pilotStatsSplash: ["Wodowania", "Splashdowns"],
  pilotStatsDock: ["Dokowania", "Dockings"],
  pilotStatsCrashes: ["Katastrofy", "Crashes"],
  pilotStatsReverts: ["Cofnięte próby z identyfikatorem", "Identified reverted attempts"],
  pilotStatsVisits: ["Odwiedzone ciała niebieskie", "Celestial bodies visited"],
  pilotStatsBadges: ["Odznaki za te loty", "Badges for these flights"],
  pilotStatsScience: ["Zapisane punkty nauki", "Recorded science points"],
  pilotStatsExperiments: ["Różne tematy badań", "Distinct science subjects"],
  pilotStatsSoft: ["Najłagodniejsze przyziemienie", "Softest touchdown"],
  pilotStatsHard: ["Najszybsze przyziemienie", "Fastest touchdown"],
  pilotStatsLaunchShare: ["Udział w startach agencji", "Share of agency launches"],

  demoHeading: ["Wejdź do kontroli lotów", "Explore mission control"],
  demoDescription: ["Fikcyjna załoga, przykładowa telemetria i wydania Gazety.", "A fictional crew with sample telemetry and newspaper editions."],
  demoWatch: ["Oglądaj lot", "Watch a flight"],
  demoAtlas: ["Otwórz Atlas", "Explore the atlas"],
  demoNews: ["Czytaj Gazetę", "Read the papers"],
  demoScience: ["Przykładowe badania z fikcyjnej kariery.", "Sample experiments from the fictional campaign."],
  views: ["Widoki", "Views"],
  language: ["Język", "Language"],
  scanTab: ["Pokrycie skanów", "Scan coverage"],
  scanLayer: ["Warstwa", "Layer"],
  scanBiome: ["Biomy", "Biomes"],
  scanTerrain: ["Wysokość terenu", "Terrain elevation"],
  scanVisual: ["Obraz powierzchni", "Surface imagery"],
  scanGrid: ["Procent komórek mapy · tło poglądowe", "Share of map cells · illustrative basemap"],
  scanShared: ["Razem", "Combined"],
  scanBoth: ["Obaj piloci", "Both pilots"],
  scanMapLabel: ["Mapa pokrycia skanów SCANsat", "SCANsat coverage map"],
  scanWaiting: ["Czekamy na pierwszy skan z aktywnego statku w Lunie.", "Waiting for a first scan from an actively flown vessel in Luna."],
  scanError: ["Nie udało się odczytać pokrycia skanów.", "Scan coverage could not be loaded."],
  scanNote: ["Kolory pokazują nowe obszary zeskanowane przez każdego pilota. Wcześniejsze mapy z zapisu i skany w tle nie są przypisywane.", "Colours show new areas scanned by each pilot. Imported maps and background scans are excluded."],
  scanEmpty: ["Brak pokrycia w tej warstwie.", "No coverage in this layer."],
  scanSample: ["Fikcyjne skany demonstracyjne", "Fictional demo scans"],
  scanLoading: ["Wczytywanie pokrycia…", "Loading coverage…"],
  scienceMap: ["Mapa", "Map"],
  scienceTab: ["Nauka", "Science"],
  scienceAllBiomes: ["Wszystkie biomy", "All biomes"],
  scienceBiome: ["Biom", "Biome"],
  scienceLeft: ["Pokaż tylko pozostałe badania", "Show remaining research only"],
  scienceFromImport: ["Import z Luny", "Luna import"],
  scienceImportOwner: [(name, n, pts) => name + " · " + n + " tematów z importu · " + pts + " pkt",
    (name, n, pts) => name + " · " + n + " imported subjects · " + pts + " pts"],
  scienceImported: [(n) => "Tematy wczytane z Luny: " + n, (n) => "Subjects imported from Luna: " + n],
  sciencePartial: [
    (n) => "Tematy z Luny: " + n + ". Lista nowych możliwości pojawi się po synchronizacji katalogu z gry.",
    (n) => "Luna subjects: " + n + ". New opportunities appear once the game has synced its catalogue."
  ],
  scienceUntested: ["Brak wyniku", "Not yet credited"],
  scienceEquipment: ["Wyniki liczą się po transmisji lub odzyskaniu próbki. Dostępność nowych badań zależy od sprzętu i odblokowanych technologii.", "Results count after transmission or recovery. New experiments depend on equipment and unlocked technology."],
  scienceRemaining: [(n) => "Zostało " + n + " pkt", (n) => n + " points left"],
  scienceComplete: ["Wyczerpane", "Exhausted"],
  scienceNoBiome: ["Całe ciało", "Body-wide"],
  sciencePoints: ["pkt", "pts"],
  scienceRanking: ["Punkty od włączenia rejestracji", "Points since tracking began"],
  scienceRecent: ["Ostatnio zaliczone", "Recently credited"],
  scienceNoAwards: ["Pierwsze zaliczenie pojawi się po odebraniu danych z gry.", "The first award appears after the game reports it."],
  scienceError: ["Dane nauki są chwilowo niedostępne.", "Science data is temporarily unavailable."],
  scienceBody: ["Planeta lub księżyc", "Planet or moon"],
  flightPhoto: ["Kadr z gry", "In-game photo"],
  connecting: ["Łączenie…", "Connecting…"],
  demoBadge: ["DEMO · dane fikcyjne", "DEMO · fictional data"],
  privateBadge: ["Kanał prywatny", "Private channel"],
  "v.overview": ["Przegląd", "Overview"],
  "v.tracker": ["Atlas", "Atlas"],
  "v.broadcast": ["Transmisja", "Broadcast"],
  "v.missions": ["Misje", "Missions"],
  "v.history": ["Kronika", "Chronicle"],
  "v.news": ["Gazeta", "Newspapers"],
  "tab.tracker": ["Atlas", "Atlas"],
  "tab.news": ["Gazeta", "News"],
  clockDay: [(y, d, t) => `Rok ${y} · Dzień ${d} · ${t}`, (y, d, t) => `Year ${y} · Day ${d} · ${t}`],
  clockUt: [(n, ut) => `czas gry: ${n} · UT ${ut}`, (n, ut) => `game time: ${n} · UT ${ut}`],
  themeTitle: [(n) => `Motyw: ${n}. Kliknij, aby zmienić.`, (n) => `Theme: ${n}. Click to switch.`],
  lowDisk: ["Mało miejsca · zapis okresowy wstrzymany", "Low disk space · periodic saving paused"],
  chronicleDown: ["Kronika niedostępna · telemetria w pamięci", "Chronicle unavailable · telemetry kept in memory"],
  connLost: ["Przerwa w połączeniu · oczekiwanie na wznowienie", "Connection lost · waiting to resume"],
  chronicleUnavailable: ["Kronika chwilowo niedostępna.", "Chronicle unavailable right now."],
  // states and phases
  "s.online": ["na żywo", "live"],
  "s.stale": ["nieaktualne", "stale"],
  "s.offline": ["offline", "offline"],
  ago: [(x) => `${x} temu`, (x) => `${x} ago`],
  now: ["teraz", "now"],
  noSignal: ["brak sygnału", "no signal"],
  "p.idle": ["Brak aktywnej telemetrii", "No active telemetry"],
  "p.pad": ["Na wyrzutni", "On the pad"],
  "p.ascent": ["Wznoszenie", "Ascent"],
  "p.coast": ["Lot balistyczny", "Coasting"],
  "p.insertion": ["Wejście na orbitę", "Orbit insertion"],
  "p.orbit": ["Na orbicie", "In orbit"],
  "p.landing": ["Lądowanie", "Landing"],
  "p.touchdown": ["Wylądował", "Touchdown"],
  "p.surface": ["Na powierzchni", "On the surface"],
  "sit.PRELAUNCH": ["Na wyrzutni", "On the pad"],
  "sit.FLYING": ["W locie", "Flying"],
  "sit.ORBITING": ["Na orbicie", "In orbit"],
  "sit.LANDED": ["Na powierzchni", "Landed"],
  "sit.SPLASHED": ["Na wodzie", "Splashed down"],
  "sit.SUB_ORBITAL": ["Lot suborbitalny", "Sub-orbital"],
  "sit.ESCAPING": ["Trajektoria ucieczki", "Escape trajectory"],
  "sit.DOCKED": ["Zadokowany", "Docked"],
  splashed: ["Wodowanie", "Splashdown"],
  waitingReading: ["Oczekiwanie na pomiar", "Waiting for a reading"],
  noVessel: ["Brak aktywnego pojazdu", "No active vessel"],
  vesselFallback: ["Pojazd", "Vessel"],
  "c.liftoff": ["Start", "Liftoff"],
  "c.stage": [(n) => `Aktywacja stopnia ${n.stage}`, (n) => `Stage ${n.stage} activated`],
  "c.separation": ["Oddzielenie stopnia", "Stage separation"],
  "c.orbit": ["Orbita osiągnięta", "Orbit reached"],
  "c.deorbit": ["Zejście z orbity", "Deorbit"],
  "c.approach": ["Początek podejścia", "Approach begins"],
  "c.contact": ["Kontakt z powierzchnią", "Surface contact"],
  "c.splash": ["Wodowanie", "Splashdown"],
  "c.soi": [(n) => `Strefa wpływu: ${n.body || "nowe ciało"}`, (n) => `Sphere of influence: ${n.body || "new body"}`],
  launchConfirmed: ["Start potwierdzony", "Liftoff confirmed"],
  launchSkip: ["Pomiń animację", "Skip animation"],
  "k.launch": ["Start", "Launch"],
  "k.landing": ["Lądowanie", "Landing"],
  "k.splashdown": ["Wodowanie", "Splashdown"],
  "k.orbit": ["Wejście na orbitę", "Orbit insertion"],
  "k.flyby": ["Przelot", "Flyby"],
  "k.crash": ["Katastrofa", "Crash"],
  "k.docking": ["Dokowanie", "Docking"],
  "k.undocking": ["Rozłączenie", "Undocking"],
  crashAnalysis: ["Co ustalili analitycy", "What the analysts found"],
  "crash.water": ["KSP zarejestrowało uderzenie w wodę, a Luna potwierdziła utratę pojazdu.", "KSP recorded a water impact and Luna confirmed the vessel's destruction."],
  "crash.terrain": ["KSP zarejestrowało uderzenie w teren, a Luna potwierdziła utratę pojazdu.", "KSP recorded a terrain impact and Luna confirmed the vessel's destruction."],
  "crash.destroyed": ["Luna potwierdziła utratę pojazdu. Przyczyna pozostaje nieustalona.", "Luna confirmed the vessel's destruction. The cause is undetermined."],
  crashImpact: ["Prędkość uderzenia z logu gry", "Impact speed from the game log"],
  crashTolerance: ["Tolerancja części z logu gry", "Part tolerance from the game log"],
  crashRatio: ["Stosunek prędkości do tolerancji", "Speed relative to tolerance"],
  crashLastSpeed: ["Prędkość w ostatniej próbce", "Speed in the last sample"],
  crashVertical: ["Prędkość pionowa w ostatniej próbce", "Vertical speed in the last sample"],
  crashLastAltitude: ["Ostatnia wysokość nad powierzchnią", "Last height above the surface"],
  crashLastStage: ["Ostatni stopień", "Last stage"],
  crashSample: [(at, n) => "Ostatni odczyt: " + at + " · próbki z końcówki lotu: " + n,
    (at, n) => "Last reading: " + at + " · final flight samples: " + n],
  crashNoSample: ["Brak próbki telemetrii z ostatnich sekund.", "No telemetry sample from the final seconds."],
  "k.staging": ["Oddzielenie stopnia", "Stage separation"],
  "b.orbit": ["Orbita", "Orbit"],
  "m.launch": ["Pierwszy start", "First launch"],
  "m.orbit": ["Pierwsza orbita", "First orbit"],
  "m.landing": ["Pierwsze lądowanie", "First landing"],
  "m.splashdown": ["Pierwsze wodowanie", "First splashdown"],
  // readings
  speed: ["Prędkość", "Speed"],
  altitude: ["Wysokość", "Altitude"],
  seaLevel: ["Wysokość n.p.m.", "Altitude above sea level"],
  apoapsis: ["Apoapsyda", "Apoapsis"],
  periapsis: ["Peryapsyda", "Periapsis"],
  orbitalSpeed: ["Prędkość orbitalna", "Orbital speed"],
  vspeed: ["Prędkość pionowa", "Vertical speed"],
  climbing: ["Wznosi się", "Climbing"],
  descending: ["Opada", "Descending"],
  aboveTerrain: ["Nad terenem", "Above terrain"],
  stage: ["Stopień", "Stage"],
  throttle: ["Przepustnica", "Throttle"],
  mass: ["Masa", "Mass"],
  toAp: ["Do apoapsydy", "To apoapsis"],
  toPe: ["Do peryapsydy", "To periapsis"],
  location: ["Miejsce", "Location"],
  beforeContact: ["Opadał przed kontaktem", "Descent before contact"],
  notRecorded: ["nie zarejestrowano", "not recorded"],
  sinceContact: ["Od kontaktu", "Since contact"],
  missionTime: ["Czas misji", "Mission time"],
  fuel: ["Paliwo", "Fuel"],
  flightEnvironment: ["Warunki lotu", "Flight conditions"],
  revertedAttempt: ["Próba cofnięta", "Attempt reverted"],
  showReverted: [(n) => "Pokaż cofnięte próby (" + n + ")", (n) => "Show reverted attempts (" + n + ")"],
  showCareer: ["Wróć do lotów z kariery", "Back to career flights"],
  externalTemp: ["Temperatura otoczenia", "External temperature"],
  hotPart: ["Część najbliżej limitu", "Part closest to thermal limit"],
  thermalLimit: ["% limitu", "% of limit"],
  gLoad: ["Przeciążenie", "G-load"],
  mach: ["Liczba Macha", "Mach number"],
  pressure: ["Ciśnienie dynamiczne", "Dynamic pressure"],
  oxidizer: ["Utleniacz", "Oxidizer"],
  charge: ["Energia", "Charge"],
  noReading: ["brak odczytu", "no reading"],
  noReadingShip: ["brak odczytu z tego statku", "no reading from this vessel"],
  readingAt: [(x) => `odczyt: ${x}`, (x) => `read at ${x}`],
  rising: [(x) => `▲ rośnie ${x}`, (x) => `▲ rising ${x}`],
  falling: [(x) => `▼ maleje ${x}`, (x) => `▼ falling ${x}`],
  units: ["j.", "u"],
  stageMass: [(s, m) => `stopień ${s} · ${m}`, (s, m) => `stage ${s} · ${m}`],
  sameTime: ["ten sam czas gry", "same game time"],
  later: [(x) => `${x} później`, (x) => `${x} later`],
  earlier: [(x) => `${x} wcześniej`, (x) => `${x} earlier`],
  // the signal: what is known about a pilot's computer
  sigLive: [(x) => `Lot na żywo, odczyt sprzed ${x}`, (x) => `Live flight, reading ${x} old`],
  sigStale: [(x) => `Sygnał nieaktualny od ${x}`, (x) => `Signal out of date for ${x}`],
  sigLost: ["Sygnał urwany w locie", "Signal lost in flight"],
  sigWaiting: ["Połączone, bez danych lotu", "Connected, no flight data"],
  sigOff: ["Nie nadaje", "Not transmitting"],
  sigUnknown: ["Brak połączenia z PATO", "No connection to PATO"],
  wayGame: ["KSP", "KSP"],
  wayLauncher: ["Launcher", "Launcher"],
  wayFlight: ["Lot", "Flight"],
  waySends: ["nadaje", "transmitting"],
  wayAnswers: ["odpowiada", "responding"],
  wayNoData: ["brak danych", "no data"],
  waySilent: ["brak wieści", "no word"],
  watchFlight: [(id) => (inflect(id) ? `Zobacz lot ${inflect(id).gen}` : `Zobacz lot: ${pname(id)}`), (id) => `Watch ${pname(id)}’s flight`],
  showPilot: [(id) => (inflect(id) ? `Pokaż ${inflect(id).acc}` : `Pokaż: ${pname(id)}`), (id) => `Show ${pname(id)}`],
  signalDetails: ["Szczegóły", "Details"],
  waitingFlight: ["Czekamy na lot", "Waiting for a flight"],
  waitingFlightOf: [(id) => (inflect(id) ? `Czekamy na lot ${inflect(id).gen}` : `Czekamy na lot: ${pname(id)}`), (id) => `Waiting for ${pname(id)}’s flight`],
  waitingText: ["PATO jest połączone z grą i czeka na dane lotu. Wczytaj statek albo wyłącz pauzę, a lot pojawi się tu sam.",
    "PATO is connected to the game and waiting for flight data. Load a vessel or unpause, and the flight will appear here."],
  noFlightEver: ["Jeszcze bez lotu", "No flight yet"],
  firstRecord: ["Zapis zacznie się przy pierwszym starcie.", "Recording begins with the first launch."],
  lastWas: [(x) => `Ostatnio: ${x}`, (x) => `Last: ${x}`],
  noEnding: ["końca nie zapisano", "no recorded ending"],
  // the evening
  whatNext: ["Co następne?", "What’s next?"],
  sesTonight: ["Dzisiejsza sesja", "This session"],
  sesEvening: ["Tak minął wieczór", "How the evening went"],
  sesOver: ["Tak minęła sesja", "How the session went"],
  sesPrevious: ["Poprzednia sesja", "The previous session"],
  sesWaitingNote: ["Nowa sesja czeka na pierwszy start.", "A new session is waiting for its first launch."],
  sesFirst: ["Sesja czeka na pierwszy start", "The session is waiting for its first launch"],
  sesEmpty: ["Tu zbierze się Wasza sesja", "Your session will gather here"],
  sesEmptyText: ["Po starcie zobaczysz tu przebieg lotów i momenty warte powtórki.", "After a launch, this shows how the flights went and the moments worth replaying."],
  sesNoMoments: ["Momenty pojawią się po pierwszej orbicie, lądowaniu albo katastrofie.", "Moments appear after the first orbit, landing or crash."],
  sesLoading: ["Wczytywanie sesji…", "Loading the session…"],
  sesError: ["Nie udało się wczytać sesji. Spróbujemy ponownie za chwilę.", "The session could not be loaded. Trying again shortly."],
  sesSince: [(x) => `od ${x}, trwa`, (x) => `since ${x}, under way`],
  sesCurve: ["Przebieg sesji: loty obu pilotów w czasie, między powierzchnią a orbitą. Schemat, nie skala.",
    "Course of the session: both pilots’ flights in time, between the surface and orbit. Not to scale."],
  curveOrbit: ["Orbita", "Orbit"],
  curveGround: ["Powierzchnia", "Surface"],
  momCrash: [(v) => `Katastrofa: ${v}`, (v) => `${v} crashes`],
  momReturn: [(v) => `${v}: orbita i powrót`, (v) => `${v}: orbit and back`],
  momBack: [(who, kind) => `${who} wraca i ${kind === "splashdown" ? "woduje" : "ląduje"}`, (who, kind) => `${who} is back with a ${kind === "splashdown" ? "splashdown" : "landing"}`],
  momBackText: [(x) => `Po katastrofie udany lot ${x}.`, (x) => `After the crash, a good flight by ${x}.`],
  momTouch: [(v, kind, body) => `${v}: ${kind === "splashdown" ? "wodowanie" : "lądowanie"}${body && body !== "Kerbin" ? ", " + body : ""}`,
    (v, kind, body) => `${v}: ${kind === "splashdown" ? "splashdown" : "landing"}${body && body !== "Kerbin" ? ", " + body : ""}`],
  momOrbit: [(v, body) => `${v} na orbicie${body && body !== "Kerbin" ? ", " + body : ""}`, (v, body) => `${v} in orbit${body && body !== "Kerbin" ? ", " + body : ""}`],
  momDocking: [(v) => `${v}: dokowanie`, (v) => `${v} docks`],
  momFlyby: [(v, body) => `${v}: przelot${body ? ", " + body : ""}`, (v, body) => `${v}: flyby${body ? ", " + body : ""}`],
  momHitGround: [(x) => `Uderzenie w ziemię z prędkością ${x}.`, (x) => `Hit the ground at ${x}.`],
  momHitWater: [(x) => `Uderzenie w wodę z prędkością ${x}.`, (x) => `Hit the water at ${x}.`],
  momLost: ["Statek stracony. Prędkości uderzenia nie zapisano.", "Vessel lost. No impact speed was recorded."],
  momAfterLaunch: [(x) => `Czas od startu: ${x}.`, (x) => `Time since launch: ${x}.`],
  momOrbitThen: [(a, kind, b) => `Orbita o ${a}, ${kind === "splashdown" ? "wodowanie" : "lądowanie"} o ${b}.`, (a, kind, b) => `Orbit at ${a}, ${kind === "splashdown" ? "splashdown" : "landing"} at ${b}.`],
  momSpeed: [(x) => `Prędkość przy zetknięciu: ${x}.`, (x) => `Speed on contact: ${x}.`],
  momNoSpeed: ["Prędkości zetknięcia nie zapisano.", "No contact speed was recorded."],
  momStillUp: ["Lot trwa.", "The flight is under way."],
  momUnknownEnd: ["Końca lotu nie zapisano.", "The end of the flight was not recorded."],
  momDockedWith: [(x) => `Połączenie: ${x}.`, (x) => `Docked with ${x}.`],
  momBadges: [(names, more) => `Odznaka: ${names}${more ? ` i jeszcze ${more}` : ""}`, (names, more) => `Badge: ${names}${more ? ` and ${more} more` : ""}`],
  replayOf: [(x) => `Powtórka: ${x}`, (x) => `Replay: ${x}`],
  paperNo: [(n) => `Gazeta nr ${n}`, (n) => `Paper no. ${n}`],
  "n.orbit": [(n) => plural(n, "orbita", "orbity", "orbit"), (n) => (n === 1 ? "orbit" : "orbits")],
  "n.splashdown": [(n) => plural(n, "wodowanie", "wodowania", "wodowań"), (n) => (n === 1 ? "splashdown" : "splashdowns")],
  "n.landing": [(n) => plural(n, "lądowanie", "lądowania", "lądowań"), (n) => (n === 1 ? "landing" : "landings")],
  "n.docking": [(n) => plural(n, "dokowanie", "dokowania", "dokowań"), (n) => (n === 1 ? "docking" : "dockings")],
  "n.flyby": [(n) => plural(n, "przelot", "przeloty", "przelotów"), (n) => (n === 1 ? "flyby" : "flybys")],
  "n.crash": [(n) => plural(n, "katastrofa", "katastrofy", "katastrof"), (n) => (n === 1 ? "crash" : "crashes")],
  "n.badge": [(n) => plural(n, "odznaka", "odznaki", "odznak"), (n) => (n === 1 ? "badge" : "badges")],
  sesReverted: [(n) => `${n} ${plural(n, "cofnięta próba nie liczy się", "cofnięte próby nie liczą się", "cofniętych prób nie liczy się")}`,
    (n) => `${n} reverted ${n === 1 ? "attempt" : "attempts"} not counted`],
  sesHideReverted: ["Ukryj cofnięte próby", "Hide reverted attempts"],
  duelWon: ["Miększe wodowanie:", "Softest splashdown:"],
  duelDraw: [(x) => `Remis w wodowaniu: ${x}`, (x) => `Splashdowns level at ${x}`],
  // overview
  nowInAgency: ["Teraz w agencji", "Now at the agency"],
  sharedWorld: ["Pozycje w układzie", "System positions"],
  toTracker: ["Atlas →", "Atlas →"],
  recentEvents: ["Ostatnie wydarzenia", "Recent events"],
  toHistory: ["Kronika →", "Chronicle →"],
  fromPress: ["Z prasy", "From the press"],
  toNews: ["Gazeta →", "Newspapers →"],
  agencyRecord: ["Dorobek agencji", "Agency record"],
  toPatches: ["Naszywki →", "Patches →"],
  replay: ["Powtórka", "Replay"],
  away: ["Podczas Twojej nieobecności", "While you were away"],
  awayFirst: ["Ostatnio w agencji", "Lately at the agency"],
  awaySince: [(d) => `od ${d}`, (d) => `since ${d}`],
  awayNone: ["Od Twojej ostatniej wizyty w kronice nie przybyło żadnych zdarzeń.", "No new chronicle events since your last visit."],
  awayFirstNone: ["Pierwsza wizyta w kronice? Najnowsze zdarzenia agencji znajdziesz niżej.", "First time in the chronicle? The agency's latest events are listed below."],
  awayAtLeast: [(n) => "Co najmniej " + n + " zdarzeń", (n) => "At least " + n + " events"],
  awayCount: [
    (n) => n === 1 ? "1 nowe zdarzenie" : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? `${n} nowe zdarzenia` : `${n} nowych zdarzeń`,
    (n) => n === 1 ? "1 new event" : `${n} new events`,
  ],
  bothOffline: ["Obaj piloci są offline. Telemetria pojawi się tu, gdy ktoś uruchomi grę.", "Both pilots are offline. Telemetry will show up here when someone starts the game."],
  lastSeenAt: ["Ostatnio widziani", "Last seen"],
  noObservation: ["Brak obserwacji", "No observations yet"],
  missionsLink: ["Misje", "Missions"],
  historyLink: ["Kronika i powtórki", "Chronicle and replays"],
  newsLink: ["Gazeta", "Newspapers"],
  launches: ["Starty", "Launches"],
  orbits: ["Orbity", "Orbits"],
  landings: ["Lądowania", "Landings"],
  splashdowns: ["Wodowania", "Splashdowns"],
  bodiesVisited: ["Ciała w kronice", "Bodies in the chronicle"],
  softest: ["Najmiękkie lądowanie", "Softest landing"],
  recentEntries: ["z wpisów na tej stronie kroniki", "from entries on this chronicle page"],
  allTime: ["od początku kroniki", "since the chronicle began"],
  noRecords: ["Pierwsze naszywki czekają na pierwszy start.", "The first patches are waiting for the first launch."],
  // Fun Lab: the safety board, the passport, the away desk and the duck
  safetyHead: ["Tu pracuje się bezpiecznie", "A safe workplace"],
  safetyDays: [
    (n) => n === 1 ? "dzień bez katastrofy" : "dni bez katastrofy",
    (n) => n === 1 ? "day without a crash" : "days without a crash",
  ],
  safetyNone: ["katastrof w kronice", "crashes in the chronicle"],
  safetyWaiting: ["Licznik ruszy z pierwszym startem.", "The counter starts with the first launch."],
  safetyLast: [(ship, who, d) => `Ostatnia: ${ship} · ${who} · ${d}`, (ship, who, d) => `Last one: ${ship} · ${who} · ${d}`],
  safetyCount: [(n) => `Katastrof w kronice: ${n}`, (n) => `Crashes in the chronicle: ${n}`],
  safetyFact: ["fakt z kroniki", "chronicle fact"],
  safetyQuip: [
    [
      "Licznik zeruje ręcznie Dział BHP. Ostatnio zrobił to z wyraźną ulgą, że ktoś w ogóle lata.",
      "Tablicę zamówiono z zapasem cyfr. Dział Zakupów uznał to za nieuzasadniony optymizm.",
      "Kask obowiązkowy także przy oglądaniu powtórek.",
      "Rekord bezpieczeństwa najłatwiej pobić, nie latając. Dyrekcja nie wyklucza tej strategii.",
      "Dział BHP przypomina: grawitacja nie bierze urlopu, nawet gdy piloci biorą.",
    ],
    [
      "The safety office resets the counter by hand. Last time it did so with visible relief that anyone was flying at all.",
      "The board was ordered with spare digits. Procurement called it unjustified optimism.",
      "Helmets are mandatory when watching replays, too.",
      "The easiest way to break the safety record is not to fly. The board has not ruled this out.",
      "Health and safety reminds everyone that gravity does not take holidays, even when pilots do.",
    ],
  ],
  safetyToday: ["Od katastrofy minęło mniej niż 24 godziny. Dział BHP czeka na protokół.", "The crash was less than 24 hours ago. Health and safety is waiting for the report."],
  safetyClean: ["Tablica czeka na pierwszą okazję. Dział BHP też, choć oficjalnie się nie przyznaje.", "The board awaits its first occasion. So does the safety office, though it will not say so."],
  passport: ["Paszport agencji", "Agency passport"],
  passportAgency: ["Agencja", "Agency"],
  passportEmpty: ["Brak potwierdzonych wizyt w tym widoku.", "No confirmed visits in this view."],
  passportEarlier: ["Wpisy historyczne · kampania nieustalona", "Historical entries · campaign unknown"],
  realDays: ["Pełne doby po 24 h · czas rzeczywisty", "Full 24-hour days · real time"],
  passportScope: ["Pierwszy potwierdzony wpis każdego rodzaju na danym ciele.", "The first confirmed entry of each kind on each body."],
  passportLegacy: ["Wcześniejsze wpisy bez rozpoznanej kampanii znajdziesz w Kronice.", "Earlier entries without an identified campaign are in the Chronicle."],
  missionAtlas: ["Otwórz mapę", "Open the map"],
  missionScience: ["Sprawdź badania", "Check science"],
  missionScans: ["Sprawdź skany", "Check scan coverage"],
  missionNoStart: ["Do zaliczenia po starcie misji", "Counts after the mission starts"],
  missionEarlier: [(what) => `Wcześniej: ${what}. To było przed startem misji, więc się nie liczy.`, (what) => `Earlier: ${what}. That was before the mission started, so it does not count.`],
  peUnder: ["pod powierzchnią · lot suborbitalny", "below the surface · sub-orbital"],
  missionHostHint: ["Gospodarz uruchamia misję. Oboje możecie wcześniej zaplanować lot.", "The host starts the mission. Both pilots can plan the flight now."],
  passportUnplanned: ["wizyta nieplanowana", "unplanned visit"],
  awayTally: ["Bilans przerwy", "While you were gone"],
  awayHeadline: ["Nagłówek przerwy", "The headline you missed"],
  awayArchive: ["Z archiwum na dziś", "From the archive, today"],
  awayArchiveNote: ["Codziennie inny numer z archiwum gazety.", "A different issue from the archive each day."],
  readInPaper: ["Czytaj w Gazecie", "Read in the papers"],
  pressSays: ["Co na to prasa", "What the papers said"],
  duckDenial: [
    "Biuro Prasowe dementuje: kaczka nie wykonała beczki. Był to manewr orientacyjny, zaplanowany od początku.",
    "The Press Office denies that the duck did a barrel roll. It was an orientation manoeuvre, planned from the start.",
  ],
  // missions
  missionsTitle: ["Misje agencji", "Agency missions"],
  missionToday: ["Co dziś lecimy?", "What are we flying today?"],
  missionTogether: ["Razem", "Together"],
  missionSoloPilot: ["Cel solo pilota", "Solo goal by pilot"],
  missionConfirmed: ["PATO zaliczy automatycznie", "PATO will confirm it"],
  missionOtherPilot: ["Podgląd celu. Każdy pilot rozpoczyna lot solo ze swojego konta.", "Goal preview. Each pilot starts a solo mission from their own account."],
  missionAnotherActive: [(name) => `W toku: ${name}. Najpierw zakończ tę misję.`, (name) => `In progress: ${name}. Finish it before starting another.`],
  missionStartHint: ["Kliknij przed lotem. Liczą się zdarzenia od rozpoczęcia misji.", "Start before you fly. Only events after the mission starts count."],
  missionIdeas: ["Propozycje lotu z Atlasu", "Flight ideas from the Atlas"],
  missionWorking: ["Zapisuję…", "Saving…"],
  missionUnknown: ["Nie udało się potwierdzić zapisu. Sprawdź aktualny stan misji.", "The save could not be confirmed. Check the current mission status."],
  missionRefresh: ["Sprawdź stan misji", "Check mission status"],
  missionTodayNoIdeas: ["Atlas nie podpowiada jeszcze konkretnego celu. Możesz przejrzeć badania i skany.", "The Atlas has no specific suggestion yet. You can still browse science and scan coverage."],
  missionChoose: ["Wybierz cel wyprawy", "Choose an objective"],
  missionStages: ["Zaliczone etapy", "Completed steps"],
  missionSolo: ["Solo", "Solo"],
  missionRecent: ["Ostatnie ukończone wyprawy", "Recently completed expeditions"],
  missionAbandon: ["Zakończ próbę", "End this attempt"],
  missionAbandonConfirm: ["Zakończyć tę próbę i wybrać nowy cel?", "End this attempt and choose a new objective?"],
  missionAbandonFailed: ["Nie udało się zakończyć próby.", "Could not end the attempt."],
  missionCompleteStep: ["Etap zaliczony", "Step confirmed"],
  missionWaitingStep: ["Oczekuje na zdarzenie", "Awaiting an event"],
  missionRevertedStep: ["Cofnięto lot. Etap czeka na kolejny wynik.", "Flight reverted. A replacement result is needed."],
  missionStockRequired: ["Na tym serwerze rejestrowanie orbit Kerbinu jest wyłączone.", "Kerbin orbit events are disabled on this server."],
  missionWaitingCampaign: ["PATO czeka na identyfikator kampanii. Wczytaj karierę z aktywnym dodatkiem PATO w KSP.", "PATO is waiting for the campaign ID. Load a career with the PATO KSP add-on enabled."],
  missionLegacy: ["Wyprawa rozpoczęta przed powiązaniem misji z kampanią.", "Expedition started before campaign matching was introduced."],
  missionCoverage: [(pct) => `Wspólne pokrycie komórek · ${pct}`, (pct) => `Shared cell coverage · ${pct}`],
  missionFirstScan: ["Pierwszy skan. Czekamy na dane.", "First scan. Waiting for data."],
  kerbinMission: ["Pierwsza orbita Kerbinu", "First Kerbin orbit"],
  kerbinMissionRule: ["Wejdź na orbitę Kerbinu po rozpoczęciu misji. PATO zaliczy potwierdzony wpis w Kronice.", "Enter Kerbin orbit after starting the mission. A confirmed Chronicle entry counts."],
  minmusMission: ["Wyprawa na Minmusa", "Minmus expedition"],
  minmusMissionRule: ["Jeden pilot wchodzi na orbitę Minmusa, drugi ląduje. Możecie lecieć w różnych sesjach.", "One pilot orbits Minmus and the other lands. You can fly in different sessions."],
  munMission: ["Lądowanie na Munie", "Land on the Mun"],
  munMissionRule: ["Każdy pilot musi raz wylądować na Munie od rozpoczęcia misji.", "Each pilot has to land on the Mun once after the mission starts."],
  missionLabel: ["Misja", "Mission"],
  mInProgress: ["Misja w toku", "Mission in progress"],
  mComplete: ["Misja zakończona", "Mission complete"],
  mReady: ["Gotowa do rozpoczęcia", "Ready to start"],
  mWaitHost: ["Czekamy na gospodarza", "Waiting for the host"],
  mSample: ["Przykładowy przebieg", "Sample run"],
  mPreview: ["Podgląd misji w demie", "Mission preview in the demo"],
  mStart: ["Rozpocznij misję", "Start the mission"],
  mStartAgain: ["Rozpocznij kolejną wyprawę", "Start another expedition"],
  mShowSample: ["Pokaż przykładową misję", "Show a sample mission"],
  mUnavailable: ["Misje chwilowo niedostępne.", "Missions unavailable right now."],
  mFailed: ["Nie udało się rozpocząć misji.", "Could not start the mission."],
  mReading: ["Odczyt misji…", "Reading the mission…"],
  mOpen: ["Otwórz misje", "Open missions"],
  mNone: ["Brak aktywnej misji", "No active mission"],
  // tracker
  objects: ["Obiekty", "Objects"],
  lunaFleet: ["Flota serwera Luna", "Luna server fleet"],
  zoomLevel: ["Poziom mapy", "Map level"],
  "z.system": ["Układ", "System"],
  "z.orbit": ["Orbita", "Orbit"],
  "z.surface": ["Powierzchnia", "Surface"],
  tagLive: ["na żywo", "live"],
  tagStale: ["nieaktualne", "stale"],
  tagLastSeen: ["ostatnio widziany", "last seen"],
  tagApprox: ["kierunek orbity przybliżony", "orbit direction approximate"],
  tagTrueScale: ["skala rzeczywista", "true scale"],
  tagSchematic: ["schemat, nie skala", "schematic, not to scale"],
  tagGrid: ["siatka szer./dł.", "lat/lon grid"],
  peBelow: ["pod powierzchnią", "below the surface"],
  atmosphere: [(x) => `atmosfera ${x}`, (x) => `atmosphere ${x}`],
  unknownBody: [(b) => `Brak promienia ciała ${b}, więc tu mapa nie ma skali.`, (b) => `No radius is known for ${b}, so the map has no scale here.`],
  noPosition: ["Pozycja oczekuje na dane.", "Waiting for a position."],
  elsewhere: [(n, b) => `${n}: ${b}`, (n, b) => `${n}: ${b}`],
  escaping: ["trajektoria wychodzi poza kadr", "trajectory leaves the frame"],
  vesselHistory: ["Historia pojazdu", "Vessel history"],
  activeTelemetry: ["Aktywna telemetria", "Active telemetry"],
  lastObservation: ["Ostatnia obserwacja", "Last observation"],
  trackingAll: ["Wszyscy", "All pilots"],
  trackingLive: ["W locie na żywo", "Live flights"],
  trackingOrbit: ["Na orbicie", "In orbit"],
  trackingNone: ["Brak lotów na żywo i potwierdzonych obiektów na orbicie.", "No live flights or confirmed orbiting objects."],
  trackingNoSnapshot: ["Stan orbit z Luny jest chwilowo niedostępny.", "Luna orbital inventory is temporarily unavailable."],
  trackingUnassigned: ["Pilot nieustalony", "Pilot unconfirmed"],
  trackingLastPilot: ["Ostatni pilot", "Last pilot"],
  observedVessels: ["Obserwowane pojazdy", "Observed vessels"],
  position: ["Pozycja", "Position"],
  gameTime: ["Czas gry", "Game time"],
  source: ["źródło", "source"],
  resources: ["Zasoby", "Resources"],
  details: ["Szczegóły", "Details"],
  lunaLast: ["Ostatni odczyt", "Last reading"],
  lunaWait: ["Oczekiwanie na odczyt", "Waiting for a reading"],
  lunaFail: ["Nie można odświeżyć floty", "Cannot refresh the fleet"],
  lunaTrunc: ["pierwsze 500 pojazdów", "first 500 vessels"],
  lunaNoPos: ["Brak współrzędnych", "No coordinates"],
  lunaNone: ["Brak pojazdów z Luny.", "No vessels from Luna."],
  lunaDown: ["Flota chwilowo niedostępna.", "Fleet unavailable right now."],
  noAltitude: ["brak wysokości", "no altitude"],
  latLon: [(a, b) => `Szerokość / długość: ${a}° / ${b}°`, (a, b) => `Latitude / longitude: ${a}° / ${b}°`],
  // broadcast: one sentence on what to watch, by phase
  "w.pad": ["Statek stoi na wyrzutni. Start poznasz po tym, że zacznie się wznosić.", "The vessel is on the pad. You will see the launch when it starts climbing."],
  "w.ascent": [(b, atm) => "Patrz na apoapsydę. " + (atm ? `${b}: atmosfera kończy się na ${atm} km.` : "Pokazuje, jak wysoko doleci statek."),
    (b, atm) => "Watch the apoapsis. " + (atm ? `${b}’s atmosphere ends at ${atm} km.` : "It shows how high the vessel will get.")],
  "w.coast": ["Statek leci bez ciągu. Patrz, ile zostało do apoapsydy.", "The vessel is coasting. Watch the time left to apoapsis."],
  "w.insertion": [(b, atm) => "Patrz na peryapsydę. " + (atm ? `Gdy przekroczy ${atm} km, orbita ominie atmosferę.` : "Gdy przekroczy zero, tor ominie powierzchnię."),
    (b, atm) => "Watch the periapsis. " + (atm ? `Above ${atm} km the orbit clears the atmosphere.` : "Above zero the path clears the surface.")],
  "w.orbit": [(b, atm) => "Patrz na peryapsydę, najniższy punkt orbity." + (atm ? ` Powyżej ${atm} km atmosfera nie hamuje statku.` : ""),
    (b, atm) => "Watch the periapsis, the lowest point of the orbit." + (atm ? ` Above ${atm} km the atmosphere does not slow the vessel.` : "")],
  "w.landing": ["Patrz na opadanie. Jeśli statek dotknie powierzchni przy 8 m/s lub więcej, PATO zapisze twarde lądowanie.",
    "Watch the descent rate. At 8 m/s or more on contact, PATO records a hard landing."],
  "w.touchdown": [(x) => (x ? `Zetknięcie z prędkością ${x}.` : "Prędkości zetknięcia nie zapisano."), (x) => (x ? `Contact at ${x}.` : "No contact speed was recorded.")],
  "w.surface": ["Statek stoi. Następny ruch to start.", "The vessel is at rest. The next move is a launch."],
  cutText: ["Ta strona straciła połączenie z PATO i łączy się ponownie. Lot może trwać dalej.",
    "This page lost its connection to PATO and is reconnecting. The flight may still be going on."],
  staleText: [(x) => `Od ${x} nie ma nowych odczytów. Liczby poniżej są z ostatniego sygnału.`, (x) => `No new readings for ${x}. The numbers below come from the last signal.`],
  lostTitle: [(v) => `Straciliśmy sygnał: ${v}`, (v) => `Signal lost: ${v}`],
  lostText: [(x, last) => `Ostatni odczyt przyszedł ${x} temu${last ? ": " + last : ""}. Nie wiemy, jak skończył się lot.`,
    (x, last) => `The last reading came ${x} ago${last ? ": " + last : ""}. We don’t know how the flight ended.`],
  offTitle: [(n) => `${n}: brak nadawania`, (n) => `${n} is not transmitting`],
  offText: ["Nic nie przychodzi z komputera pilota. Lot pojawi się tu po uruchomieniu gry z PATO.", "Nothing is arriving from the pilot’s computer. The flight will appear here once the game is started with PATO."],
  nobodyTitle: ["Nikt teraz nie nadaje", "Nobody is transmitting now"],
  nobodyText: [(x) => (x ? `Ostatni sygnał: ${x}.` : "Lot pojawi się tu po uruchomieniu gry z PATO."), (x) => (x ? `Last signal: ${x}.` : "A flight will appear here once the game is started with PATO.")],
  seeEvening: ["Zobacz przebieg sesji", "See how the session went"],
  lastEventOf: [(id) => (inflect(id) ? `Ostatnio u ${inflect(id).gen}` : `Ostatnio: ${pname(id)}`), (id) => `${pname(id)}’s last event`],
  hardFrom: ["twarde lądowanie od 8 m/s", "hard landing from 8 m/s"],
  atmTo: [(x) => `atmosfera do ${x} km`, (x) => `atmosphere up to ${x} km`],
  keepPilot: [(id) => (inflect(id) ? `Trzymaj ${inflect(id).acc} na ekranie` : `Trzymaj na ekranie: ${pname(id)}`), (id) => `Keep ${pname(id)} on screen`],
  releasePilot: [(id) => (inflect(id) ? `Odepnij ${inflect(id).acc}` : `Odepnij: ${pname(id)}`), (id) => `Unpin ${pname(id)}`],
  keptNote: [(id) => (inflect(id) ? `Na stałe trzymasz ${inflect(id).acc}.` : `Na stałe na ekranie: ${pname(id)}.`), (id) => `You keep ${pname(id)} on screen.`],
  backTo: [(id) => (inflect(id) ? `Wróć do ${inflect(id).gen}` : `Wróć: ${pname(id)}`), (id) => `Back to ${pname(id)}`],
  lastPosition: ["Ostatnia znana pozycja", "Last known position"],
  chartBefore: [(x) => `${x} przed utratą sygnału`, (x) => `${x} before the signal dropped`],
  chartMetric: ["Dane na wykresie", "Chart metric"],
  phaseAuto: ["Według fazy lotu", "By flight phase"],
  flightMap: ["Minimapa", "Flight map"],
  bcOrbit: ["Orbita", "Orbit"],
  bcSurface: ["Powierzchnia", "Surface"],
  bcSystem: ["Układ", "System"],
  bcMotion: ["Ruch i pozycja", "Motion and position"],
  bcVehicle: ["Pojazd i zasoby", "Vehicle and resources"],
  bcSchematic: ["Schemat orbity", "Orbital schematic"],
  planTitle: ["Prognoza lotu", "Flight forecast"],
  planCoast: ["Prognoza na obecnym kursie, bez kolejnego odpalenia silnika", "Predicted from the current trajectory, without another burn"],
  brakeTitle: ["Margines hamowania", "Braking margin"],
  brakeDistance: ["Droga hamowania", "Braking distance"],
  brakeTime: ["Czas hamowania", "Braking time"],
  brakeMargin: ["Zapas nad terenem", "Height margin"],
  brakeInsufficient: ["Za mało ciągu w górę, żeby wyhamować opadanie.", "Too little upward thrust to arrest the descent."],
  brakeVacuum: ["Szacunek przy pełnym ciągu gotowych silników i obecnym ustawieniu statku.", "Estimate at full thrust from ignited engines in the current attitude."],
  brakeCurrent: ["Szacunek przy obecnym ciągu i ustawieniu statku.", "Estimate at current thrust and attitude."],
  brakeLimits: ["Zakłada teren na obecnej wysokości oraz stałą masę i ciąg. Pomija opór, zapas paliwa i rozruch silników.", "Assumes level terrain, constant mass and thrust. Excludes drag, propellant reserves and engine spool-up."],
  planCompare: ["Porównanie kursu", "Trajectory comparison"],
  planSaveBefore: ["Zapisz kurs przed korektą", "Save course before correction"],
  planForgetBefore: ["Wyczyść porównanie", "Clear comparison"],
  planBefore: ["Przed korektą", "Before correction"],
  planNowCourse: ["Obecny kurs", "Current course"],
  planAfterNode: ["Po manewrze z węzła", "After the planned maneuver"],
  planNodeNote: ["Obliczenie zakłada wykonanie węzła zgodnie z planem.", "Assumes the maneuver node is executed as planned."],
  planNodeDv: ["Δv węzła", "Node Δv"],
  planSavedCourse: ["Zapisany kurs", "Saved course"],
  planNoCourse: ["Brak prognozy dla tego kursu", "No forecast for this course"],
  reviewCursor: ["Odczyt wykresu", "Chart sample"],
  reviewLive: ["Wróć na żywo", "Back to live"],
  reviewVertical: ["Prędkość pionowa", "Vertical speed"],
  reviewAgo: [(s, name) => `Zapis ${name} · ${s} s przed zamrożeniem`, (s, name) => `${name} snapshot · ${s} s before freeze`],
  planRendezvous: ["Spotkanie orbitalne", "Orbital rendezvous"],
  planLander: ["Lądownik", "Lander"],
  planOrbiter: ["Moduł orbitalny", "Orbiter"],
  planClosest: ["Najbliższe podejście", "Closest approach"],
  planDistance: ["Odległość przy minięciu", "Miss distance"],
  planRelativeSpeed: ["Prędkość względna", "Relative speed"],
  planWindow: ["Horyzont prognozy", "Prediction horizon"],
  planNow: ["Teraz", "Now"],
  planFlyby: ["Przelot koło Muna", "Mun flyby"],
  planAltitude: ["Wysokość przelotu", "Flyby altitude"],
  planEntry: ["Wejście w atmosferę Kerbina", "Kerbin atmospheric entry"],
  planImpact: ["Uderzenie w Muna", "Mun impact"],
  planReturnPe: ["Perycentrum przy Kerbinie", "Periapsis at Kerbin"],
  planNoApproach: ["Prognoza spotkania pojawi się, gdy oba pojazdy będą na orbitach wokół tego samego ciała.", "The approach forecast appears when both craft are in orbit around the same body."],
  "plan.free_return": ["Swobodny powrót", "Free return"],
  "plan.miss": ["Powrót wymaga korekty", "Return requires a correction"],
  "plan.mun_orbit": ["Tor pozostaje przy Munie", "The trajectory stays at the Mun"],
  "plan.mun_impact": ["Tor przecina powierzchnię Muna", "The trajectory intersects the Mun"],
  "plan.unknown": ["Powrót niepotwierdzony", "Return unconfirmed"],
  "plan.undock": ["Rozłączenie", "Undocking"],
  "plan.separate": ["Separacja", "Separation"],
  "plan.dock": ["Dokowanie", "Docking"],
  missionLog: ["Dziennik misji", "Mission log"],
  noNotes: ["Jeszcze bez zdarzeń w tym locie.", "No events in this flight yet."],
  autoFollow: ["Autośledzenie", "Auto-follow"],
  operatorNoBrake: ["Za mały ciąg", "Insufficient thrust"],
  followPilot: ["Śledzony pilot", "Followed pilot"],
  fullscreen: ["Pełny ekran", "Full screen"],
  chartWindow: [(x, s) => `${x} · ostatnie ${s} s`, (x, s) => `${x} · last ${s} s`],
  atmLine: [(x) => `granica atmosfery ${x}`, (x) => `edge of the atmosphere ${x}`],
  surfaceLine: ["powierzchnia", "surface"],
  noMeasurements: ["Brak pomiarów", "No measurements"],
  nextPoint: ["Następny punkt", "Next apsis"],
  // chronicle
  historyTitle: ["Kronika lotów", "Flight chronicle"],
  historyLede: ["Potwierdzone zdarzenia obu pilotów, najnowsze na górze. Przy każdym czeka zapis czarnej skrzynki.", "Confirmed events of both pilots, newest first. Each comes with its black-box recording."],
  pilot: ["Pilot", "Pilot"],
  bothPilots: ["Obaj piloci", "Both pilots"],
  kind: ["Rodzaj", "Kind"],
  allKinds: ["Wszystkie", "All"],
  vessel: ["Statek", "Vessel"],
  vesselName: ["Nazwa pojazdu", "Vessel name"],
  quickKind: ["Szybki filtr rodzaju", "Quick filter by kind"],
  newer: ["Nowsze", "Newer"],
  older: ["Starsze", "Older"],
  blackBox: ["Czarna skrzynka", "Black box"],
  close: ["Zamknij", "Close"],
  chooseRecord: ["Wybierz zapis przy zdarzeniu.", "Pick a recording next to an event."],
  play: ["Odtwórz", "Play"],
  pause: ["Pauza", "Pause"],
  blackBoxJoke: ["Pomarańczowa, jak każda porządna czarna skrzynka.", "Orange, like every proper black box."],
  altitudeRecord: ["Zapis wysokości", "Altitude record"],
  replaySample: ["Oś powtórki", "Replay timeline"],
  replayCamera: ["Kamera powtórki", "Replay camera"],
  replayFollow: ["Pościgowa", "Chase"],
  replayGround: ["Naziemna", "Ground"],
  replayScheme: ["Schemat · umowny kadłub, teren i pozycja kamery", "Schematic · illustrative craft, terrain and camera"],
  replayBack: ["Cofnij 5 sekund", "Back 5 seconds"],
  replayNext: ["Przeskocz 5 sekund", "Forward 5 seconds"],
  replayRate: ["Tempo", "Speed"],
  replayChart: ["Wykres", "Chart"],
  replayVertical: ["Prędkość pionowa", "Vertical speed"],
  replayGap: ["Przerwa w zapisie", "Recording gap"],
  replayMissingTerrain: ["Brak pomiaru nad terenem", "Height above terrain unavailable"],
  replayStage: [(n) => `Zmiana stopnia · ${n}`, (n) => `Stage change · ${n}`],
  replayEventTimeUnknown: ["Czas zdarzenia poza osią zapisu", "Event time outside the recording"],
  replaySampleTime: [(s) => `Próbka z ${s}`, (s) => `Sample at ${s}`],
  patches: ["Osiągnięcia", "Achievements"],
  sessions: ["Bilans sesji", "Session tally"],
  noSessions: ["Brak sesji.", "No sessions."],
  noConfirmed: ["Brak potwierdzonych zdarzeń", "No confirmed events"],
  noConfirmedDot: ["Brak potwierdzonych zdarzeń.", "No confirmed events."],
  notYet: ["jeszcze nie", "not yet"],
  achAgency: ["Agencja", "Agency"],
  achHidden: ["Ukryte osiągnięcie", "Hidden achievement"],
  achHiddenHint: ["Odblokuj, aby poznać szczegóły.", "Unlock it to see the details."],
  achPending: ["wkrótce: czeka na sprawdzenie w prawdziwej grze", "coming later: awaits a real-play check"],
  achSince: [(d) => "Liczone od " + d, (d) => "Counted since " + d],
  achCount: [(n, all) => `${n} z ${all} odblokowanych`, (n, all) => `${n} of ${all} unlocked`],
  achievements: [(n) => `${n} · osiągnięcia`, (n) => `${n} · achievements`],
  noMatch: ["Brak pasujących zdarzeń na tej stronie.", "No matching events on this page."],
  phaseShort: ["Faza", "Phase"],
  toEvent: ["Do zdarzenia", "To the event"],
  altWord: [(x) => `wysokość ${x}`, (x) => `altitude ${x}`],
  activeStage: [(n) => `aktywny stopień ${n}`, (n) => `active stage ${n}`],
  fellBefore: [(x) => `opadał ${x} przed kontaktem`, (x) => `descending at ${x} before contact`],
  reaction: [(e) => `Reakcja ${e}`, (e) => `Reaction ${e}`],
  replayUnavailable: ["Zapis jest niedostępny.", "Recording unavailable."],
  reactionFail: ["Nie udało się zapisać reakcji.", "Could not save the reaction."],
  // press
  newsTitle: ["Gazeta", "Newspapers"],
  newsLede: ["Jedno zdarzenie, dwie redakcje. Depesza podaje to, co zapisała telemetria. Felietony to już sprawa redakcji.", "One event, two newsrooms. The dispatch states what the telemetry recorded. The columns are the editors' business."],
  keyFact: ["Fakty z telemetrii", "Telemetry facts"],
  keySatire: ["Satyra redakcji", "Editorial satire"],
  dispatch: ["Fakty z telemetrii · depesza z dziennika lotów", "Telemetry facts · dispatch from the flight log"],
  fPilot: ["Pilot", "Pilot"],
  fPlace: ["Miejsce", "Location"],
  fTime: ["Czas", "Time"],
  fGame: ["Czas gry", "Game time"],
  fAlt: ["Wysokość przy potwierdzeniu", "Altitude at confirmation"],
  fFall: ["Opadanie przed kontaktem", "Descent before contact"],
  toRecord: ["Zapis lotu w Kronice", "Flight record in the chronicle"],
  illustration: ["Ilustracja redakcyjna", "Editorial illustration"],
  photoBadge: ["Zdjęcie z gry", "In-game photo"],
  pressSwitch: ["Gazeta w tym wydaniu", "Paper in this edition"],
  issueNo: [(n) => `nr ${n}`, (n) => `No. ${n}`],
  fromArchive: ["Z archiwum", "From the archive"],
  openIssue: [(n) => `Czytaj nr ${n}`, (n) => `Read No. ${n}`],
  issueElsewhere: [(n) => `Nr ${n} · na wcześniejszej stronie archiwum`, (n) => `No. ${n} · on an earlier archive page`],
  artBadge: ["Ilustracja · fikcja", "Illustration · fiction"],
  photoNote: [(who, at) => `Autentyczny kadr z rozgrywki · ${who} · ${at}`, (who, at) => `Authentic frame from the game · ${who} · ${at}`],
  artNote: ["Ilustracja redakcyjna. Scena fikcyjna, nie zapis lotu.", "Editorial illustration. A fictional scene, not a flight record."],
  adBadge: ["Reklama", "Advertisement"],
  summaryKind: ["Podsumowanie wieczoru", "Evening summary"],
  summaryLead: ["Wydanie zbiorcze · z kroniki wieczoru", "Round-up edition · from the evening's chronicle"],
  summaryCounts: ["Zdarzenia wieczoru", "The evening's events"],
  summaryPlayers: ["Piloci", "Pilots"],
  summaryPhotos: ["Kadry wieczoru", "Frames of the evening"],
  seriesPart: [(n) => "część " + n, (n) => "part " + n],
  seriesClosed: ["zakończona", "closed"],
  seriesEarlier: ["wcześniej:", "earlier:"],
  seriesIssue: [(n) => "nr " + n, (n) => "no. " + n],
  paperSwitch: ["Która gazeta", "Which paper"],
  "o.summary": ["Komunikat uroczysty na zakończenie wieczoru", "Ceremonial statement at the close of the evening"],
  "t.summary": ["Wieczór w skrócie!", "The evening in brief!"],
  firstEdition: ["Pierwsze wydanie ukaże się po potwierdzonym zdarzeniu.", "The first edition comes out after a confirmed event."],
  undated: ["bez daty", "undated"],
  seal: ["PATO SPACE AGENCY ★ BIURO PRASOWE ★", "PATO SPACE AGENCY ★ PRESS OFFICE ★"],
  "cap.launch": ["Rakieta wznosi się nad wyrzutnią.", "A rocket climbs above the launch pad."],
  "cap.orbit": ["Statek z panelami słonecznymi okrąża planetę.", "A spacecraft with solar panels circles the planet."],
  "cap.landing": ["Lądownik stoi na powierzchni.", "A lander stands on the surface."],
  "cap.splashdown": ["Kapsuła kołysze się na wodzie obok kaczki.", "A capsule bobs on the water next to a duck."],
  "o.tagline": ["Biuletyn uroczysty Biura Prasowego", "The Press Office's ceremonial bulletin"],
  "o.satire": ["Satyra · felieton urzędowy", "Satire · official column"],
  "o.launch": ["Komunikat uroczysty w sprawie startu", "Ceremonial statement on the launch"],
  "o.orbit": ["Komunikat uroczysty w sprawie orbity", "Ceremonial statement on the orbit"],
  "o.landing": ["Komunikat uroczysty w sprawie lądowania", "Ceremonial statement on the landing"],
  "o.splashdown": ["Komunikat uroczysty w sprawie wodowania", "Ceremonial statement on the splashdown"],
  "o.foot": ["Z wyrazami uroczystego szacunku, Biuro Prasowe PATO", "With ceremonial respect, the PATO Press Office"],
  "t.tagline": ["Pierwsi na miejscu. Czasem przed zdarzeniem.", "First on the scene. Sometimes before the event."],
  "t.satire": ["Satyra", "Satire"],
  "t.launch": ["Zniknął z wyrzutni!", "Gone from the pad!"],
  "t.orbit": ["Krąży nad nami!", "Circling above us!"],
  "t.landing": ["Stoi i milczy!", "Standing in silence!"],
  "t.splashdown": ["Afera ręcznikowa!", "Towel scandal!"],
  "t.foot": ["Redakcja czuwa. Ręcznik w pogotowiu.", "The newsroom is on watch. Towel at the ready."],
};
let lang = "en";
const t = (key, ...a) => {
  const pair = L[key];
  if (!pair) return key;
  const v = pair[lang === "en" ? 1 : 0];
  return typeof v === "function" ? v(...a) : v;
};
const loc = () => (lang === "en" ? "en-GB" : "pl-PL");
const plural = (n, one, few, many) =>
  n === 1 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many;
// Polish needs a pilot's name in two more cases. Only endings with one safe answer are
// inflected; for any other name the sentence is built around the name as given.
function inflect(id) {
  const name = pname(id);
  // Adjectives: Suchy, Suchego. A doubled consonant (Jerry) marks a borrowed name.
  if (/^\p{L}{2,}y$/u.test(name) && !/(\p{L})\1y$/u.test(name)) return { gen: name.slice(0, -1) + "ego", acc: name.slice(0, -1) + "ego" };
  if (!/^\p{L}{2,}a$/u.test(name)) return null;
  const stem = name.slice(0, -1);
  const gen = /i$/.test(stem) ? stem : /[kgl]$/.test(stem) ? stem + "i" : /[aeiouy]j$/.test(stem) ? stem.slice(0, -1) + "i" : stem + "y";
  return { gen, acc: stem + "ę" };
}

/* ---------- safe markup ---------- */
// Names of players and vessels come from outside. Everything interpolated is escaped.
class Raw {
  constructor(s) {
    this.s = s;
  }
}
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const part = (v) =>
  v instanceof Raw ? v.s : Array.isArray(v) ? v.map(part).join("") : v == null || v === false ? "" : esc(v);
function h(strings, ...vals) {
  let out = strings[0];
  for (let i = 0; i < vals.length; i++) out += part(vals[i]) + strings[i + 1];
  return new Raw(out);
}
// Replaces markup only when it changed, and keeps keyboard focus on the same control.
function setHTML(node, markup) {
  const s = markup instanceof Raw ? markup.s : esc(markup);
  if (node.__h === s) return;
  const active = document.activeElement,
    focus = node.contains(active) && active.dataset.fk;
  node.innerHTML = s;
  node.__h = s;
  // The server forbids inline style attributes, so bar lengths are set through the DOM.
  for (const bar of node.querySelectorAll("[data-w]")) bar.style.width = bar.dataset.w + "%";
  if (focus)
    for (const b of node.querySelectorAll("[data-fk]"))
      if (b.dataset.fk === focus) {
        b.focus({ preventScroll: true });
        break;
      }
}
function put(node, txt) {
  if (node.textContent !== txt) node.textContent = txt;
}
const icon = (name, cls = "i") => h`<svg class="${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const KIND_ICONS = {
  crash: '<path d="M12 2l2.4 6.7L21 6l-3.4 5.4 4.4 4.2-6.8-.2-3.2 6.4-2.8-6.4-7.2.2 4.6-4.2L3 6l6.6 2.7Z"/><path d="M12 9v4m0 3h.01"/>',
  launch: '<path d="M12 1.500c3.300 2.800 5 6.500 5 10.800V16H7v-3.700C7 8 8.700 4.300 12 1.500Z"/><path d="M7 12.500 3.800 18H7ZM17 12.500l3.200 5.500H17ZM9.800 17.500h4.400L12 22.500Z"/><circle class="hole" cx="12" cy="9" r="1.900"/>',
  orbit: '<circle cx="12" cy="12" r="4.600"/><ellipse class="line" cx="12" cy="12" rx="10.300" ry="4.300" transform="rotate(-28 12 12)"/><circle cx="20.600" cy="7.400" r="2"/>',
  landing: '<path d="M8.300 3.500h7.400L18.500 11h-13Z"/><path class="line" d="M7.500 11 4.500 19.500M16.500 11l3 8.500M2 20h5M17 20h5M12 11v3.500"/><path d="M9.500 14h5v2.500h-5Z"/>',
  splashdown: '<path d="M5.300 13.500a6.700 6.700 0 0 1 13.400 0Z"/><path class="line" d="M1.500 17.500q2.600-2.500 5.200 0t5.300 0 5.200 0 5.300 0M4 21.500q2.600-2.500 5.300 0t5.200 0 5.300 0"/>',
  staging: '<path d="M12 1.500c2.600 2.200 4 5 4 8.300V11H8V9.800c0-3.300 1.400-6.100 4-8.300Z"/><path d="M8.500 14.500h7V21l-3.500-2.200L8.500 21Z"/><path class="line" d="M4.500 12.800h3M16.500 12.800h3"/>',
};
KIND_ICONS.docking = '<path d="M2 9h6v6H2ZM16 9h6v6h-6Z"/><path class="line" d="M8 12h8M11 9.500 13 12l-2 2.500"/>';
KIND_ICONS.undocking = '<path d="M2 9h6v6H2ZM16 9h6v6h-6Z"/><path class="line" d="M8 12h2.500M13.500 12H16M10.500 9.500 9 12l1.500 2.500M13.500 9.500 15 12l-1.500 2.500"/>';
const kindIcon = (kind) => h`<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${new Raw(KIND_ICONS[kind === "flyby" ? "orbit" : kind] || "")}</svg>`;
const node = (kind) => h`<span class="tl-node">${kindIcon(kind)}</span>`;
const SEAL = (text) =>
  `<circle class="s-line" cx="60" cy="60" r="56"/><circle class="s-line thin" cx="60" cy="60" r="52"/><circle class="s-line thin" cx="60" cy="60" r="35"/><text class="s-text"><textPath href="#sealring" textLength="274" lengthAdjust="spacing">${esc(text)}</textPath></text><use href="#duck" x="37" y="35" width="46" height="46"/>`;
const EMOJI = ["👏", "😂", "💀", "🫡"];
// Windows 10 has no glyph for the salute. The classic "o7" stands in for it.
const glyph = (() => {
  const g = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  g.font = "20px sans-serif";
  g.textBaseline = "top";
  const ink = (text) => {
    g.clearRect(0, 0, 32, 32);
    g.fillText(text, 2, 2);
    return g.getImageData(0, 0, 32, 32).data.join("");
  };
  const blank = ink(String.fromCodePoint(0x1fffe));
  return (emoji) => (emoji === "🫡" && ink(emoji) === blank ? "o7" : emoji);
})();

/* ---------- state ---------- */
const names = { p1: "Player 1", p2: "Player 2" };
for (const id of Object.keys(names)) {
  const given = document.documentElement.dataset[id];
  if (given) names[id] = given;
}
const PLAYERS = Object.keys(names);
const packet = window.PATO_FIXTURE;
$("demo-intro").hidden = !packet;
// The demo file stores each player's trace once. A frame only says which part it shows.
for (const frame of packet?.frames || [])
  for (const [id, row] of Object.entries(frame.live.players)) row.trace = packet.series[id].slice(...row.trace);
const VIEWS = ["overview", "tracker", "broadcast", "missions", "history", "news"];
const TABS = ["overview", "tracker", "broadcast", "missions", "history", "news"];
let view = "overview",
  followed = "p1",
  chosen = false,
  nowData = null,
  archive = null,
  feed = [],
  mission = null,
  stream = null,
  lastReceive = 0,
  connected = false,
  page = 0,
  replay = null,
  replayEvent = null,
  replayRequest = 0,
  replayCamera = "follow",
  playTimer = null,
  lastEvent = null,
  historyRequest = 0,
  showReverted = false,
  lastNotify = 0,
  tick = 0,
  zoom = null,
  demoMission = null,
  luna = null;
const mine = {},
  spreads = new Map(),
  keys = new Map(),
  known = new Map();
// The last visit is remembered so the overview can say what happened since then.
let since = null,
  lastVisibleAt = null;
try {
  since = Number(localStorage.getItem("pato-seen")) || null;
} catch {}
function remember() {
  lastVisibleAt = Date.now();
  try {
    localStorage.setItem("pato-seen", String(lastVisibleAt));
  } catch {}
}
function changed(name, value) {
  const key = typeof value === "string" ? value : JSON.stringify(value);
  if (keys.get(name) === key) return false;
  keys.set(name, key);
  return true;
}

/* ---------- formatting ---------- */
const nf = (x, digits = 0) =>
  x.toLocaleString(loc(), { minimumFractionDigits: digits, maximumFractionDigits: digits });
const fmt = (x, unit = "") => (Number.isFinite(x) ? nf(Math.round(x)) + (unit ? " " + unit : "") : "—");
const when = (x) => (x ? new Date(x).toLocaleString(loc(), { timeZone: "UTC", hour12: false }) + " UTC" : "—");
const clock = (x) => (x ? new Date(x).toLocaleTimeString(loc(), { timeZone: "UTC", hour12: false }) : "—");
const day = (x, weekday) =>
  new Date(x).toLocaleDateString(loc(), {
    timeZone: "UTC",
    day: "numeric",
    month: "long",
    year: "numeric",
    ...(weekday ? { weekday: "long" } : {}),
  });
// The evening is told in the reader's own time. The Chronicle keeps UTC and says so.
const hhmm = (ms) => new Date(ms).toLocaleTimeString(loc(), { hour: "2-digit", minute: "2-digit", hour12: false });
const sameEvening = (ms) => Math.abs(realNow() - ms) < 12 * 3600e3;
const atTime = (ms) => (sameEvening(ms) ? "" : new Date(ms).toLocaleDateString(loc(), { day: "numeric", month: "short" }) + ", ") + hhmm(ms);
// The demo plays a fixed fictional day, so its "now" is the newest reading.
function realNow() {
  const sampled = packet ? Object.values(nowData?.players || {}).map((row) => Date.parse(row.sample?.received_at)).filter(Number.isFinite) : [];
  return sampled.length ? Math.max(...sampled) : Date.now();
}
const shortDay = (x) => new Date(x).toLocaleDateString(loc(), { timeZone: "UTC", day: "numeric", month: "short", year: "numeric" });
const two = (n) => String(n).padStart(2, "0");
const degrees = (x, plus, minus) => nf(Math.abs(x), 1) + "° " + (x >= 0 ? plus : minus);
const latlon = (s) =>
  [s.lat_deg, s.lon_deg].every(Number.isFinite) ? degrees(s.lat_deg, "N", "S") + " · " + degrees(s.lon_deg, "E", "W") : "";
function met(s) {
  if (!Number.isFinite(s)) return "—";
  s = Math.max(0, Math.floor(s));
  const d = Math.floor(s / 86400);
  return "T+ " + (d ? d + " d " : "") + two(Math.floor((s % 86400) / 3600)) + ":" + two(Math.floor((s % 3600) / 60)) + ":" + two(s % 60);
}
// Kerbin keeps a six-hour day and a 426-day year. The game counts from year 1, day 1.
function kerbinDate(ut) {
  if (!Number.isFinite(ut)) return null;
  const s = Math.max(0, Math.floor(ut)),
    d = Math.floor(s / 21600),
    r = s % 21600;
  return t("clockDay", Math.floor(d / 426) + 1, (d % 426) + 1, two(Math.floor(r / 3600)) + ":" + two(Math.floor((r % 3600) / 60)) + ":" + two(r % 60));
}
// A reading is a number and its unit, kept apart so the unit can be set smaller.
function dist(m) {
  if (!Number.isFinite(m)) return { value: "—", unit: "" };
  const a = Math.abs(m);
  if (a < 10) return { value: nf(m, 1), unit: "m" };
  if (a < 10000) return { value: nf(Math.round(m)), unit: "m" };
  if (a < 1e7) return { value: nf(m / 1000, 1), unit: "km" };
  return { value: nf(m / 1e6, 2), unit: "Mm" };
}
function velo(v) {
  if (!Number.isFinite(v)) return { value: "—", unit: "" };
  if (Math.abs(v) < 0.05) v = 0;
  return { value: Math.abs(v) < 100 ? nf(v, 1) : nf(Math.round(v)), unit: "m/s" };
}
const words = (o) => o.value + (o.unit ? "\u00a0" + o.unit : "");
function span(s) {
  if (!Number.isFinite(s) || s < 0) return "—";
  s = Math.round(s);
  if (s < 60) return s + " s";
  if (s < 3600) return Math.floor(s / 60) + " min " + two(s % 60) + " s";
  if (s < 172800) return Math.floor(s / 3600) + " h " + two(Math.floor((s % 3600) / 60)) + " min";
  return Math.floor(s / 86400) + " d";
}
const agoText = (ms) => t("ago", span((Date.now() - ms) / 1000));
function vertical(vs) {
  if (!Number.isFinite(vs)) return { label: t("vspeed"), value: "—", unit: "" };
  return { label: Math.abs(vs) < 0.05 ? t("vspeed") : vs > 0 ? t("climbing") : t("descending"), ...velo(Math.abs(vs)) };
}
function trend(rate) {
  if (!Number.isFinite(rate) || Math.abs(rate) < 1) return "";
  const a = Math.abs(rate),
    pace = a < 1000 ? nf(Math.round(a)) + " m/s" : nf(a / 1000, 1) + " km/s";
  return rate > 0 ? t("rising", pace) : t("falling", pace);
}
const kindName = (k) => (L["k." + k] ? t("k." + k) : k);
const briefName = (k) => (k === "orbit" ? t("b.orbit") : kindName(k));
const sitName = (s) => (L["sit." + s] ? t("sit." + s) : s || "—");
const pname = (id) => names[id] || id;
const ship = (s) => s?.vessel_name || t("vesselFallback");

/* ---------- reading the telemetry ---------- */
function age(row) {
  return row.age_s == null ? null : row.age_s + (performance.now() - lastReceive) / 1000;
}
function stateOf(row) {
  const a = age(row);
  if (a == null) return "offline";
  return a >= 45 ? "offline" : a >= 15 || !connected ? "stale" : "online";
}
function phaseOf(row) {
  const s = row.sample || {};
  if (s.quality === "idle" || !s.situation) return "idle";
  return row.flight?.phase || "idle";
}
// What the page knows about a pilot. A reading without a flight proves that the launcher
// and the game answer; silence proves nothing about either.
function linkOf(row) {
  const a = age(row), phase = phaseOf(row);
  // Without a connection of its own the page cannot tell what the pilots' signals do.
  if (!connected) return a != null && a < 600 && phase !== "idle" ? "cut" : "unknown";
  if (a == null) return "off";
  if (phase === "idle") return a < 45 ? "waiting" : "off";
  if (a < 45) return a < 15 ? "live" : "stale";
  // A vessel standing on the ground when the game closed is a finished flight, not a lost one.
  return a < 600 && !["pad", "touchdown", "surface"].includes(phase) ? "lost" : "off";
}
const inFlight = (row) => ["live", "stale", "cut"].includes(linkOf(row));
function signal(row) {
  const link = linkOf(row);
  if (link === "live") return tag("live", t("sigLive", fmt(age(row), "s")));
  if (link === "stale") return tag("stale", t("sigStale", fmt(age(row), "s")));
  if (link === "lost") return tag("stale", t("sigLost"));
  if (link === "waiting") return tag("linked", t("sigWaiting"));
  return tag("offline", t(link === "unknown" || link === "cut" ? "sigUnknown" : "sigOff"));
}
// The pilot's newest chronicle entry, in words.
function latestOf(id) {
  const seen = feed.find((x) => x.player_id === id && x.type !== "staging"), kept = story?.last?.[id];
  const e = !seen || (kept && Date.parse(kept.real_timestamp) > Date.parse(seen.real_timestamp)) ? kept : seen;
  if (!e) return null;
  const at = Date.parse(e.real_timestamp),
    speed = Number.isFinite(e.touchdown_m_s) ? words(velo(e.touchdown_m_s)) : "";
  if (!known.has(e.id)) known.set(e.id, e);
  return { e, text: [kindName(e.type), atTime(at), speed, e.type === "launch" ? t("noEnding") : ""].filter(Boolean).join(", ") };
}
// The drawing for a flight follows its phase, so a descent to the Mun is not shown as a launch.
function sceneOf(row, phase) {
  const sit = row.sample?.situation;
  if (["landing", "touchdown", "surface"].includes(phase))
    return sit === "SPLASHED" || row.flight?.touchdown?.kind === "splashed" ? "splashdown" : "landing";
  if (["coast", "insertion", "orbit"].includes(phase)) return "orbit";
  return { ORBITING: "orbit", ESCAPING: "orbit", DOCKED: "orbit", LANDED: "landing", SPLASHED: "splashdown" }[sit] || "launch";
}
function phaseLabel(row, phase) {
  const s = row.sample || {};
  if (!s.situation) return t("waitingReading");
  if (phase === "touchdown" && row.flight?.touchdown?.kind === "splashed") return t("splashed");
  if (phase === "surface" || (phase === "orbit" && s.situation !== "ORBITING")) return sitName(s.situation);
  return t("p." + phase);
}
function nextPoint(s) {
  const points = [
    [t("toAp"), s.time_to_ap_s, s.ap_m],
    [t("toPe"), s.time_to_pe_s, s.pe_m],
  ].filter(([, tt, height]) => Number.isFinite(tt) && tt >= 0 && height > 0);
  if (!points.length) return null;
  const [label, tt] = points.sort((a, b) => a[1] - b[1])[0];
  return { label, value: span(tt), unit: "" };
}
function parts(row) {
  const s = row.sample || {},
    f = row.flight || {},
    low = Number.isFinite(s.agl_m),
    speed = { label: t("speed"), ...velo(s.speed_m_s) };
  return {
    s,
    f,
    speed,
    alt: { label: t("altitude"), ...dist(s.alt_m) },
    sea: { label: t("seaLevel"), ...dist(s.alt_m) },
    ap: { label: t("apoapsis"), ...dist(s.ap_m) },
    pe: { label: t("periapsis"), ...dist(s.pe_m), sub: s.pe_m < 0 ? t("peUnder") : trend(f.pe_rate_m_s), up: s.pe_m >= 0 && f.pe_rate_m_s > 0 },
    orbital: Number.isFinite(s.orbit_speed_m_s) ? { label: t("orbitalSpeed"), ...velo(s.orbit_speed_m_s) } : speed,
    climb: vertical(f.vspeed_m_s),
    ground: { label: low ? t("aboveTerrain") : t("altitude"), ...dist(low ? s.agl_m : s.alt_m) },
    stage: Number.isInteger(s.stage)
      ? { label: t("stage"), value: String(s.stage), unit: "", sub: Number.isFinite(s.mass_t) ? nf(s.mass_t, 1) + " t" : "" }
      : null,
    throttle: Number.isFinite(s.throttle)
      ? {
          label: t("throttle"),
          value: nf(s.throttle * 100),
          unit: "%",
          sub: Number.isInteger(s.stage) && Number.isFinite(s.mass_t) ? t("stageMass", s.stage, nf(s.mass_t, 1) + " t") : "",
        }
      : null,
    fuel: (() => {
      const pct = row.resources?.fuel_pct;
      return pct == null ? null : { label: t("fuel"), value: nf(pct), unit: "%", warn: pct < 15 };
    })(),
    toAp: { label: t("toAp"), value: s.ap_m > 0 && Number.isFinite(s.time_to_ap_s) ? span(s.time_to_ap_s) : "—", unit: "" },
    next: nextPoint(s),
    place: { label: t("location"), value: f.touchdown?.body || s.body || "—", unit: "", sub: latlon(s) },
    before: {
      label: t("beforeContact"),
      ...velo(f.touchdown?.speed_m_s),
      sub: Number.isFinite(f.touchdown?.speed_m_s) ? "" : t("notRecorded"),
    },
    since: { label: t("sinceContact"), value: span(s.game_ut - f.touchdown?.game_ut), unit: "" },
  };
}
// Four readings by phase. The first is the one the sentence above them names.
function gaugesFor(row, phase) {
  const p = parts(row),
    atm = BODIES[p.s.body]?.[1],
    edge = (r) => (atm && !(p.s.pe_m < 0 && r === p.pe) ? { ...r, sub: t("atmTo", atm), up: false } : r),
    fall = { ...p.climb, sub: t("hardFrom") };
  const set = {
    pad: [p.stage, p.alt, p.fuel, p.throttle],
    ascent: [edge(p.ap), p.climb, p.alt, p.throttle],
    coast: [p.toAp, p.ap, p.alt, p.speed],
    insertion: [edge(p.pe), p.ap, p.toAp, p.orbital],
    orbit: [edge(p.pe), p.ap, p.next || p.toAp, p.orbital],
    landing: [fall, p.ground, p.speed, p.fuel || p.throttle],
    touchdown: [p.before, p.place, p.since, p.sea],
    surface: [p.place, p.sea, p.fuel],
  };
  return (set[phase] || []).filter(Boolean);
}
const hero = (row, phase) => gaugesFor(row, phase).slice(0, 3);
// The fuller list for the followed player on the map.
function details(row, phase) {
  const p = parts(row),
    toPe = { label: t("toPe"), value: p.s.pe_m > 0 && Number.isFinite(p.s.time_to_pe_s) ? span(p.s.time_to_pe_s) : "—", unit: "" },
    climbing = [p.alt, p.climb, p.speed, p.ap, p.toAp, p.stage],
    circling = [p.orbital, p.ap, p.pe, p.toAp, toPe, p.alt];
  const set = {
    pad: climbing,
    ascent: climbing,
    coast: circling,
    insertion: circling,
    orbit: circling,
    landing: [p.ground, p.climb, p.speed, p.sea, p.stage],
    touchdown: [p.place, p.before, p.since, p.sea],
    surface: [p.place, p.sea, p.speed],
  };
  return (set[phase] || []).filter(Boolean).concat({ label: t("missionTime"), value: met(p.s.met_s), unit: "" });
}
function environment(row) {
  const s = row.sample || {};
  if (s.quality !== "flight" || ["offline", "stale"].includes(stateOf(row))) return [];
  const readings = [];
  const add = (key, label, unit, digits, offset = 0, extras = {}) => {
    if (Number.isFinite(s[key])) readings.push({ label: t(label), value: nf(s[key] + offset, digits), unit, ...extras });
  };
  if (s.external_temp_k > 0) add("external_temp_k", "externalTemp", "°C", 0, -273.15);
  if (s.hot_part_temp_k > 0) {
    const ratio = s.hot_part_ratio;
    add("hot_part_temp_k", "hotPart", "°C", 0, -273.15, {
      sub: Number.isFinite(ratio) ? nf(ratio * 100) + " " + t("thermalLimit") : "",
      warn: ratio >= .85,
    });
  }
  add("g_load", "gLoad", "g", 1);
  if (s.dynamic_pressure_kpa > 0) add("mach", "mach", "", 2);
  add("dynamic_pressure_kpa", "pressure", "kPa", 1);
  return readings;
}

function environmentPanel(row) {
  const current = environment(row);
  return current.length ? h`<section class="flight-environment" aria-label="${t("flightEnvironment")}">
    <h3 class="lbl">${t("flightEnvironment")}</h3>
    <div class="flight-environment-readings">${current.map((r) => reading(r))}</div>
  </section>` : "";
}

function tanks(row) {
  const s = row.sample || {},
    r = row.resources || {};
  const tank = (label, key, name) => {
    const amount = r[key + "_u"],
      capacity = r[key + "_max_u"],
      pct = r[key + "_pct"],
      units = Number.isFinite(amount) ? fmt(amount) + (Number.isFinite(capacity) ? " / " + fmt(capacity) : "") + " " + t("units") : "";
    return {
      label,
      pct,
      low: pct != null && pct < 15,
      // Without the tank capacity there is an amount, but no honest percentage.
      text: pct != null ? nf(pct) + "%" : units || "—",
      title: name + " · " + (units ? t("readingAt", when(r.observed_at_utc)) : t("noReadingShip")),
    };
  };
  const open = Number.isFinite(s.throttle) ? s.throttle * 100 : null;
  return [
    { label: t("throttle"), pct: open, text: open == null ? "—" : nf(open) + "%", title: t("throttle") },
    tank(t("fuel"), "fuel", "LiquidFuel"),
    tank(t("oxidizer"), "ox", "Oxidizer"),
    tank(t("charge"), "energy", "ElectricCharge"),
  ];
}
function lag(from, to) {
  const d = to - from,
    n = Math.abs(d);
  if (!Number.isFinite(d)) return "";
  if (n < 1) return t("sameTime");
  const x = n < 120 ? fmt(n, "s") : n < 7200 ? fmt(n / 60, "min") : fmt(n / 3600, "h");
  return d > 0 ? t("later", x) : t("earlier", x);
}
const RANK = { landing: 9, insertion: 8, ascent: 7, touchdown: 6, coast: 5, pad: 4, orbit: 3, surface: 2 };
// The flight worth watching: live telemetry only, the most delicate phase first.
function operation() {
  if (!nowData) return null;
  let best = null;
  for (const [id, row] of Object.entries(nowData.players)) {
    const phase = phaseOf(row);
    if (phase === "idle" || stateOf(row) !== "online") continue;
    const rank = RANK[phase] || 1;
    if (!best || rank > best.rank) best = { id, row, phase, rank };
  }
  return best;
}
const allOffline = () => !nowData || (connected && Object.values(nowData.players).every((r) => stateOf(r) === "offline"));

/* ---------- bodies ---------- */
// Stock radius and atmosphere height in kilometres, and what each body circles.
const BODIES = {
  Kerbol: [261600, 600, null, "#f2c14e"],
  Moho: [250, 0, "Kerbol", "#a3826b"],
  Eve: [700, 90, "Kerbol", "#8a5fb0"],
  Gilly: [13, 0, "Eve", "#a08f82"],
  Kerbin: [600, 70, "Kerbol", "#2f8c8c"],
  Mun: [200, 0, "Kerbin", "#9a9ca3"],
  Minmus: [60, 0, "Kerbin", "#9fd0bb"],
  Duna: [320, 50, "Kerbol", "#b3563a"],
  Ike: [130, 0, "Duna", "#8a8a8a"],
  Dres: [138, 0, "Kerbol", "#a59b8f"],
  Jool: [6000, 200, "Kerbol", "#6fa34a"],
  Laythe: [500, 50, "Jool", "#3d6fa3"],
  Vall: [300, 0, "Jool", "#a7b7c4"],
  Tylo: [600, 0, "Jool", "#c9b9a6"],
  Bop: [65, 0, "Jool", "#8b7560"],
  Pol: [44, 0, "Jool", "#d6c98a"],
  Eeloo: [210, 0, "Kerbol", "#d9dde0"],
};

/* ---------- drawings ---------- */
// Labels are placed one after another and nudged until they no longer overlap.
function labeller(W, H) {
  const boxes = [],
    out = [];
  const add = (x, y, text, o = {}) => {
    const size = o.size || 12,
      w = String(text).length * size * 0.56 + 4,
      anchor = o.anchor || "start";
    let left = anchor === "end" ? x - w : anchor === "middle" ? x - w / 2 : x;
    if (left < 2) {
      x += 2 - left;
      left = 2;
    }
    if (left + w > W - 2) {
      x -= left + w - (W - 2);
      left = W - 2 - w;
    }
    let yy = y;
    const hit = (yv) => boxes.some((b) => left < b.r && left + w > b.l && yv - size < b.b && yv + 3 > b.t);
    for (let k = 1; k < 9 && hit(yy); k++) yy = y + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (size + 3);
    if (hit(yy) || yy < size || yy > H - 2) return;
    boxes.push({ l: left, r: left + w, t: yy - size, b: yy + 3 });
    out.push(h`<text x="${x.toFixed(1)}" y="${yy.toFixed(1)}" text-anchor="${anchor}" class="${(o.cls || "") + (o.who ? " tint " + o.who : "")}">${text}</text>`);
  };
  return { add, reserve: (l, t2, r, b) => boxes.push({ l, t: t2, r, b }), html: () => out };
}
const series = (rows, pick) => {
  if (!rows.length) return [];
  const end = Date.parse(rows[rows.length - 1].observed_at_utc);
  return rows.map((r, i) => ({ t: (Date.parse(r.observed_at_utc) - end) / 1000, v: pick(r, i, rows),
    stage: r.stage, disconnected: r.break_before }));
};
const sinking = (r, i, rows) => {
  if (Number.isFinite(r.vspeed_m_s)) return r.vspeed_m_s;
  const b = rows[i - 1];
  return b && !r.break_before && r.game_ut > b.game_ut ? (r.alt_m - b.alt_m) / (r.game_ut - b.game_ut) : NaN;
};
// Which line a flight phase is drawn with, and the reference it is measured against.
function chartSpec(row, phase) {
  const body = row.sample?.body,
    atm = BODIES[body]?.[1];
  if (["insertion", "orbit"].includes(phase))
    return {
      name: t("periapsis"),
      pick: (r) => r.pe_m,
      ref: atm ? { v: atm * 1000, label: t("atmLine", atm + " km"), cls: "ok" } : { v: 0, label: t("surfaceLine") },
    };
  if (["landing", "touchdown", "surface"].includes(phase))
    return { name: t("aboveTerrain"), pick: (r) => (Number.isFinite(r.agl_m) ? r.agl_m : r.alt_m), area: true, ground: true };
  return {
    name: t("altitude"),
    pick: (r) => r.alt_m,
    area: true,
    ref: atm ? { v: atm * 1000, label: t("atmLine", atm + " km"), cls: "ok" } : null,
  };
}
const niceStep = (span2) => {
  const raw = span2 / 3,
    p = Math.pow(10, Math.floor(Math.log10(raw || 1))),
    n = raw / p;
  return (n < 1.5 ? 1 : n < 3.5 ? 2 : n < 7.5 ? 5 : 10) * p;
};
function chartTrace(rows, spec, cursor) {
  const points = series(rows, spec.pick).filter((p) => p.t >= -120);
  const oldest = points.find((p) => Number.isFinite(p.v));
  // The axis starts at the oldest reading, so a fresh flight fills the chart instead
  // of leaving it half empty. Whole seconds while short, then 15-second steps to keep it steady.
  const back = -Math.min(oldest?.t ?? 0, cursor ?? 0);
  const seconds = back > 30 ? Math.ceil(back / 15) * 15 : Math.max(10, Math.ceil(back));
  return { seconds, points: points.filter((p) => p.t >= -seconds) };
}
function chartSVG(W, H, trace, spec, who, big, cursor) {
  if (W < 80 || H < 60) return h``;
  const { points: pts, seconds } = trace,
    vals = pts.map((p) => p.v).filter(Number.isFinite);
  const lab = labeller(W, H);
  if (!vals.length)
    return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${spec.name}"><text x="${W / 2}" y="${H / 2}" text-anchor="middle">${t("noMeasurements")}</text></svg>`;
  let lo = Math.min(...vals),
    hi = Math.max(...vals);
  if (spec.ground || spec.area) lo = Math.min(lo, 0);
  if (spec.ref && Number.isFinite(spec.ref.v) && spec.ref.v < hi + (hi - lo) * 2 + 1000) {
    lo = Math.min(lo, spec.ref.v);
    hi = Math.max(hi, spec.ref.v);
  }
  if (hi - lo < 1) {
    hi += 1;
    lo -= 1;
  }
  const step = niceStep(hi - lo);
  lo = Math.floor(lo / step) * step;
  hi = Math.ceil(hi / step) * step;
  const ticks = [];
  for (let v = lo; v <= hi + step / 2; v += step) ticks.push(v);
  const tickText = ticks.map((v) => words((spec.format || dist)(v)));
  const ml = Math.max(...tickText.map((s) => s.length)) * 6.6 + 14,
    mr = 12,
    mt = 12,
    mb = 26,
    w = W - ml - mr,
    hh = H - mt - mb;
  const X = (tt) => ml + ((tt + seconds) / seconds) * w,
    Y = (v) => mt + hh - ((v - lo) / (hi - lo)) * hh;
  const grid = ticks.map(
    (v, i) => h`<line class="grid" x1="${ml}" x2="${W - mr}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/>`,
  );
  ticks.forEach((v, i) => lab.add(ml - 8, Y(v) + 4, tickText[i], { anchor: "end" }));
  const middle = seconds % 10 ? Math.round(seconds / 2) : Math.floor(seconds / 10) * 5;
  for (const [tt, text] of [[-seconds, "−" + seconds + " s"], [-middle, "−" + middle + " s"], [0, t("now")]])
    lab.add(X(tt), H - 7, text, { anchor: tt === 0 ? "end" : tt === -seconds ? "start" : "middle" });
  // Break at missing readings and at a gap long enough for the signal to be stale.
  const runs = [];
  let run = null, previous;
  for (const p of pts) {
    if (p.disconnected || p.t - previous >= 15) run = null;
    previous = p.t;
    if (!Number.isFinite(p.v)) {
      run = null;
      continue;
    }
    if (!run) runs.push((run = []));
    run.push([X(p.t), Y(p.v)]);
  }
  const lines = runs.map((r) => {
    const d = r.map(([x, y], i) => (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1)).join("");
    const base = Y(Math.max(lo, 0)).toFixed(1);
    return h`${spec.area ? h`<path class="area ${who}" d="${d}L${r[r.length - 1][0].toFixed(1)} ${base}L${r[0][0].toFixed(1)} ${base}Z"/>` : ""}<path class="trace ${who}${big ? " big" : ""}" d="${d}"/>`;
  });
  let ref = "";
  if (spec.ref && spec.ref.v >= lo && spec.ref.v <= hi) {
    ref = h`<line class="ref ${spec.ref.cls || ""}" x1="${ml}" x2="${W - mr}" y1="${Y(spec.ref.v).toFixed(1)}" y2="${Y(spec.ref.v).toFixed(1)}"/>`;
    if (w > 200) lab.add(W - mr - 4, Y(spec.ref.v) - 7, spec.ref.label, { anchor: "end", cls: "ref-label " + (spec.ref.cls || "") });
  }
  const ground = spec.ground && lo <= 0 ? h`<line class="groundline" x1="${ml}" x2="${W - mr}" y1="${Y(0).toFixed(1)}" y2="${Y(0).toFixed(1)}"/>` : "";
  const last = [...pts].reverse().find((p) => Number.isFinite(p.v));
  const dot = last ? h`<circle cx="${X(last.t).toFixed(1)}" cy="${Y(last.v).toFixed(1)}" r="${big ? 7 : 5}" class="now ${who}"/>` : "";
  const stages = big ? pts.filter((p, i) => i > 0 && !p.disconnected && p.t - pts[i - 1].t < 15 && Number.isInteger(p.stage)
    && Number.isInteger(pts[i - 1].stage) && p.stage !== pts[i - 1].stage) : [];
  const stageTicks = stages.map((p) => h`<line class="review-stage" x1="${X(p.t)}" x2="${X(p.t)}" y1="${mt}" y2="${H - mb}">
    <title>${t("stage")} ${p.stage}</title></line>`);
  const marker = Number.isFinite(cursor) ? h`<line class="review-marker" x1="${X(cursor)}" x2="${X(cursor)}" y1="${mt}" y2="${H - mb}"/>` : "";
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${spec.name}">${grid}${ref}${ground}${stageTicks}${lines}${dot}${marker}${lab.html()}</svg>`;
}
// Each drawing remembers how to redraw itself, so a resize only repaints.
const sized = new Map();
const resizer = new ResizeObserver((entries) => {
  for (const e of entries) sized.get(e.target)?.();
});
function fit(host, draw) {
  if (!sized.has(host)) resizer.observe(host);
  const paint = () => setHTML(host, draw(Math.round(host.clientWidth), Math.round(host.clientHeight)));
  sized.set(host, paint);
  paint();
}
function unfit(host) {
  resizer.unobserve(host);
  sized.delete(host);
}

// The orbit view: the body at true scale, the orbit worked out from apoapsis and periapsis.
// Telemetry gives no orbital plane, so the direction of the orbit comes from longitude
// and from whether the vessel is climbing. The legend says so.
const broadcastTrails = new Map();
function rememberBroadcastTrails(players) {
  for (const [id, row] of Object.entries(players)) {
    const s = row.sample;
    if (!s?.body || ![s.lat_deg, s.lon_deg].every(Number.isFinite)) {
      broadcastTrails.delete(id);
      continue;
    }
    const identity = JSON.stringify([s.session_id, s.vessel_id || s.vessel_name, s.body]),
      observed = Date.parse(s.observed_at_utc),
      track = broadcastTrails.get(id);
    if (!Number.isFinite(observed)) continue;
    const points = track?.identity === identity ? track.points : [];
    const previous = points.at(-1);
    if (previous?.observed === observed) continue;
    if (previous && (observed < previous.observed || observed - previous.observed > 15_000)) points.length = 0;
    points.push({ observed, lat: s.lat_deg, lon: s.lon_deg });
    broadcastTrails.set(id, { identity, points: points.filter((p) => observed - p.observed <= 120_000).slice(-121) });
  }
}

function mapSVG(W, H, focus, mode, compact, selectedOnly = false) {
  if (W < 120 || H < 120 || !nowData) return h``;
  const main = nowData.players[focus]?.sample || {},
    body = main.body,
    lab = labeller(W, H);
  const players = Object.entries(nowData.players).map(([id, row]) => ({ id, row, s: row.sample || {}, state: stateOf(row) }));
  const visible = selectedOnly ? players.filter((p) => p.id === focus) : players;
  if (mode === "system" || !body) return systemSVG(W, H, focus, visible, lab, compact);
  const info = BODIES[body];
  if (!info)
    return h`<svg viewBox="0 0 ${W} ${H}"><text x="${W / 2}" y="${H / 2}" text-anchor="middle">${t("unknownBody", body)}</text></svg>`;
  if (mode === "surface") return surfaceSVG(W, H, body, visible, lab, selectedOnly);
  const R = info[0] * 1000,
    atm = info[1] * 1000,
    here = visible.filter((p) => p.s.body === body && [p.s.alt_m, p.s.lon_deg].every(Number.isFinite));
  let reach = R + Math.max(atm, 0) + R * 0.15;
  for (const p of here) {
    reach = Math.max(reach, R + p.s.alt_m);
    if (p.s.ap_m > 0 && p.s.ap_m < R * 6) reach = Math.max(reach, R + p.s.ap_m);
  }
  const cx = W / 2,
    cy = H / 2,
    k = (Math.min(W, H) / 2 - (compact ? 18 : 40)) / reach,
    P = (r, deg) => [cx + Math.cos((deg * Math.PI) / 180) * r * k, cy - Math.sin((deg * Math.PI) / 180) * r * k];
  const rings = [];
  const ringStep = niceStep(reach / 1.5);
  for (let r = ringStep; r < reach * 1.4; r += ringStep) {
    rings.push(h`<circle class="grid" cx="${cx}" cy="${cy}" r="${(r * k).toFixed(1)}"/>`);
    if (!compact && r > R * 1.05) lab.add(cx + 6, cy - r * k - 4, fmt(r / 1000 - info[0], "km"), { cls: "faint" });
  }
  lab.reserve(cx - R * k * 0.7, cy - 12, cx + R * k * 0.7, cy + 12);
  const shapes = [];
  if (atm) shapes.push(h`<circle class="atm" cx="${cx}" cy="${cy}" r="${((R + atm) * k).toFixed(1)}"/>`);
  shapes.push(h`<circle class="body" cx="${cx}" cy="${cy}" r="${(R * k).toFixed(1)}" fill="${info[3]}"/>`);
  shapes.push(h`<circle class="shade" cx="${cx}" cy="${cy}" r="${(R * k).toFixed(1)}"/>`);
  lab.add(cx, cy + 5, body.toUpperCase(), { anchor: "middle", cls: "bodyname", size: 14 });
  let approx = false;
  for (const p of here) {
    const s = p.s,
      r = R + s.alt_m,
      th = s.lon_deg,
      onGround = ["LANDED", "SPLASHED", "PRELAUNCH"].includes(s.situation);
    if (!onGround && s.ap_m > 0 && Number.isFinite(s.pe_m)) {
      const ra = R + s.ap_m,
        rp = Math.max(R * 0.02, R + s.pe_m),
        a = (ra + rp) / 2,
        e = (ra - rp) / (ra + rp);
      if (e < 0.999 && ra < R * 8) {
        approx = true;
        let cosv = e > 1e-6 ? ((a * (1 - e * e)) / r - 1) / e : 1;
        cosv = Math.max(-1, Math.min(1, cosv));
        const nu = (Math.acos(cosv) * 180) / Math.PI * ((p.row.flight?.vspeed_m_s ?? s.vspeed_m_s ?? 1) >= 0 ? 1 : -1),
          peDir = th - nu;
        let d = "";
        for (let i = 0; i <= 120; i++) {
          const v = (i / 120) * 360,
            rr = (a * (1 - e * e)) / (1 + e * Math.cos((v * Math.PI) / 180)),
            [x, y] = P(rr, peDir + v);
          d += (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
        }
        shapes.push(h`<path class="orbit ${p.id} is-${p.state}" d="${d}Z"/>`);
        const [ax, ay] = P(ra, peDir + 180);
        shapes.push(h`<circle class="apsis ${p.id}" cx="${ax.toFixed(1)}" cy="${ay.toFixed(1)}" r="4.5"/>`);
        if (!compact) lab.add(ax + 9, ay - 8, "Ap " + words(dist(s.ap_m)), { cls: "lab" });
        if (s.pe_m > -R) {
          const [qx, qy] = P(R + s.pe_m, peDir);
          shapes.push(h`<circle class="apsis pe" cx="${qx.toFixed(1)}" cy="${qy.toFixed(1)}" r="4"/>`);
          if (!compact) lab.add(qx + 9, qy + 16, "Pe " + words(dist(s.pe_m)) + (s.pe_m < 0 ? " · " + t("peBelow") : ""));
        }
      } else if (!compact) lab.add(12, H - 30, pname(p.id) + ": " + t("escaping"));
    }
    const [x, y] = P(Math.max(r, R), th);
    shapes.push(h`<g class="mark ${p.id} is-${p.state}${p.id === focus ? " focus" : ""}"><circle class="halo" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="13"/><circle class="dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="6.5"/></g>`);
    lab.reserve(x - 7, y - 7, x + 7, y + 7);
    const right = x < W - 140;
    lab.add(x + (right ? 13 : -13), y - 10, ship(s), { anchor: right ? "start" : "end", cls: "lab", who: p.id });
    if (!compact) lab.add(x + (right ? 13 : -13), y + 22, words(dist(s.alt_m)) + " · " + words(velo(s.orbit_speed_m_s ?? s.speed_m_s)), { anchor: right ? "start" : "end" });
  }
  if (atm && !compact) lab.add(cx + (R + atm) * k * 0.72, cy + (R + atm) * k * 0.72 + 14, t("atmosphere", fmt(atm / 1000, "km")), { cls: "ok" });
  const away = visible.filter((p) => p.s.body && p.s.body !== body);
  away.forEach((p, i) => lab.add(12, 22 + i * 18, t("elsewhere", pname(p.id), p.s.body), { who: p.id }));
  mapNotes.approx = approx;
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${body}">${rings}${shapes}${lab.html()}</svg>`;
}
const mapNotes = { approx: false };
function surfaceSVG(W, H, body, players, lab, selectedOnly = false) {
  const pad = 34,
    mw = Math.min(W - pad * 2, (H - pad * 2) * 2),
    mh = mw / 2,
    ox = (W - mw) / 2,
    oy = (H - mh) / 2;
  const X = (lon) => ox + ((lon + 180) / 360) * mw,
    Y = (lat) => oy + ((90 - lat) / 180) * mh;
  const grid = [];
  for (let lon = -180; lon <= 180; lon += 30) {
    grid.push(h`<line class="grid${lon === 0 ? " zero" : ""}" x1="${X(lon)}" x2="${X(lon)}" y1="${oy}" y2="${oy + mh}"/>`);
    if (lon % 60 === 0 && lon > -180 && lon < 180) lab.add(X(lon), oy + mh + 16, (lon === 0 ? "0°" : Math.abs(lon) + "° " + (lon > 0 ? "E" : "W")), { anchor: "middle", cls: "faint" });
  }
  for (let lat = -90; lat <= 90; lat += 30) {
    grid.push(h`<line class="grid${lat === 0 ? " zero" : ""}" x1="${ox}" x2="${ox + mw}" y1="${Y(lat)}" y2="${Y(lat)}"/>`);
    if (Math.abs(lat) < 90) lab.add(ox - 6, Y(lat) + 4, lat === 0 ? "0°" : Math.abs(lat) + "° " + (lat > 0 ? "N" : "S"), { anchor: "end", cls: "faint" });
  }
  lab.add(ox + 8, oy - 10, body.toUpperCase(), { cls: "bodyname" });
  const marks = [];
  const seen = new Set();
  for (const p of players) {
    const s = p.s;
    if (s.body !== body || ![s.lat_deg, s.lon_deg].every(Number.isFinite)) continue;
    seen.add(s.vessel_id || s.vessel_name);
    const x = X(s.lon_deg),
      y = Y(s.lat_deg);
    if (selectedOnly) {
      const points = broadcastTrails.get(p.id)?.points || [];
      if (points.length > 1) {
        const d = points.map((point, i) => {
          const join = i > 0 && Math.abs(point.lon - points[i - 1].lon) <= 180;
          return (join ? "L" : "M") + X(point.lon).toFixed(1) + " " + Y(point.lat).toFixed(1);
        }).join(" ");
        marks.push(h`<path class="orbit ground-trail ${p.id} is-${p.state}" d="${d}"/>`);
      }
    }
    marks.push(h`<g class="mark ${p.id} is-${p.state}"><circle class="halo" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="13"/><circle class="dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="6.5"/></g>`);
    lab.reserve(x - 7, y - 7, x + 7, y + 7);
    const right = x < W - 160;
    lab.add(x + (right ? 13 : -13), y - 8, ship(s), { anchor: right ? "start" : "end", cls: "lab", who: p.id });
    lab.add(x + (right ? 13 : -13), y + 22, latlon(s) + (Number.isFinite(s.agl_m) && !["LANDED", "SPLASHED"].includes(s.situation) ? " · " + words(dist(s.agl_m)) : ""), { anchor: right ? "start" : "end" });
  }
  // Vessels seen earlier on this body stay as dashed rings: the last place they were known.
  for (const v of selectedOnly ? [] : archive?.vessels || []) {
    const id = v.vessel_id || v.vessel_name;
    if (v.body !== body || seen.has(id) || ![v.lat_deg, v.lon_deg].every(Number.isFinite)) continue;
    seen.add(id);
    const x = X(v.lon_deg),
      y = Y(v.lat_deg);
    marks.push(h`<circle class="ghost ${v.player_id}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5"/>`);
    lab.add(x + 9, y + 4, v.vessel_name || "", { cls: "faint" });
  }
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${body}"><rect class="sea" x="${ox}" y="${oy}" width="${mw}" height="${mh}"/>${grid}${marks}${lab.html()}</svg>`;
}
function systemSVG(W, H, focus, players, lab, compact) {
  const fb = players.find((p) => p.id === focus)?.s.body || players.find((p) => p.s.body)?.s.body || "Kerbin";
  const info = BODIES[fb];
  const planet = !info ? fb : info[2] === "Kerbol" || info[2] == null ? fb : info[2];
  const moons = Object.keys(BODIES).filter((b) => BODIES[b][2] === planet);
  const cx = W * (compact ? 0.5 : 0.46),
    cy = H * 0.52,
    sc = Math.min(W, H * 1.4);
  // A wide, low panel spreads the moons sideways on flatter orbits, so they keep
  // clear of the planet and of each other's labels.
  const flat = compact ? Math.min(0.62, Math.max(0.34, H / W)) : 0.62,
    reach = compact ? Math.min(W * 0.42, (H * 0.42) / flat) : sc * 0.46,
    pr = compact ? Math.max(12, Math.min(H * 0.1, reach * 0.12)) : Math.max(14, sc * 0.07);
  const out = [];
  const spot = {};
  spot[planet] = [cx, cy, pr];
  moons.forEach((m, i) => {
    const rx = compact
        ? reach * (moons.length > 1 ? 0.5 + (i * 0.5) / (moons.length - 1) : 0.7)
        : sc * (0.2 + i * (0.26 / Math.max(1, moons.length - 1 || 1))),
      ang = -0.55 + i * 2.6;
    out.push(h`<ellipse class="track" cx="${cx}" cy="${cy}" rx="${rx.toFixed(1)}" ry="${(rx * flat).toFixed(1)}"/>`);
    const x = cx + Math.cos(ang) * rx,
      y = cy - Math.sin(ang) * rx * flat,
      r = Math.max(5, pr * Math.sqrt(BODIES[m][0] / BODIES[planet]?.[0] || 0.1) * 1.2);
    spot[m] = [x, y, r];
  });
  const color = (b) => BODIES[b]?.[3] || "#888";
  out.push(h`<circle class="body" cx="${cx}" cy="${cy}" r="${pr.toFixed(1)}" fill="${color(planet)}"/><circle class="shade" cx="${cx}" cy="${cy}" r="${pr.toFixed(1)}"/>`);
  lab.reserve(cx - pr, cy - pr, cx + pr, cy + pr);
  lab.add(cx, cy - pr - 9, planet, { anchor: "middle", cls: "lab" });
  for (const m of moons) {
    const [x, y, r] = spot[m];
    out.push(h`<circle class="body" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="${color(m)}"/>`);
    lab.reserve(x - r, y - r, x + r, y + r);
  }
  for (const m of moons) {
    const [x, y, r] = spot[m];
    lab.add(x, y - r - 8, m, { anchor: "middle", cls: "lab" });
  }
  const crowd = {};
  for (const p of players) {
    const b = p.s.body;
    if (!b || !spot[b]) continue;
    const [x0, y0, r0] = spot[b],
      n = (crowd[b] = (crowd[b] || 0) + 1),
      onGround = ["LANDED", "SPLASHED", "PRELAUNCH"].includes(p.s.situation),
      ang = ((Number.isFinite(p.s.lon_deg) ? p.s.lon_deg : 0) * Math.PI) / 180,
      rr = onGround ? r0 : r0 + 9 + n * 5;
    if (!onGround && b === planet)
      out.push(h`<circle class="orbit ${p.id} is-${p.state}" cx="${x0}" cy="${y0}" r="${rr.toFixed(1)}"/>`);
    const x = x0 + Math.cos(ang) * rr,
      y = y0 - Math.sin(ang) * rr;
    out.push(h`<g class="mark ${p.id} is-${p.state}"><circle class="dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5.5"/></g>`);
    lab.reserve(x - 6, y - 6, x + 6, y + 6);
    const right = x >= x0;
    lab.add(x + (right ? 10 : -10), y + 18, ship(p.s), { anchor: right ? "start" : "end", cls: "lab", who: p.id });
  }
  players
    .filter((p) => p.s.body && !spot[p.s.body])
    .forEach((p, i) => lab.add(10, H - 12 - i * 18, t("elsewhere", pname(p.id), p.s.body), { who: p.id }));
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${planet}">${out}${lab.html()}</svg>`;
}

/* ---------- small pieces ---------- */
const tag = (kind, text) => h`<span class="tag ${kind}">${text}</span>`;
function fresh(row) {
  const st = stateOf(row),
    a = age(row);
  return tag(st === "online" ? "live" : st, a == null ? t("noSignal") : st === "online" ? t("s.online") + " · " + fmt(a, "s") : t("s." + st) + " · " + t("ago", span(a)));
}
const reading = (r, o = {}) =>
  r
    ? h`<div class="m ${o.size || ""}${r.warn ? " warn" : ""}"><span class="lbl">${r.label}</span><span class="v num${o.accent ? " pc" : ""}">${r.value}${r.unit && r.value !== "—" ? h`<span class="u">${r.unit}</span>` : ""}</span>${r.sub ? h`<span class="d${r.up ? " up" : ""}${r.warn ? " warn" : ""}">${r.sub}</span>` : ""}</div>`
    : "";
const crop = (kind, alt, cls = "", lazy = true) =>
  h`<div class="press-crop art-${kind} ${cls}"><img src="${art}" alt="${alt}" ${lazy ? new Raw('loading="lazy"') : ""}></div>`;
const bars = (row) =>
  h`<div class="res">${tanks(row).map(
    (g) => h`<span class="lbl" title="${g.title}">${g.label}</span><span class="bar${g.pct == null ? " none" : ""}${g.low ? " low" : ""}"><i data-w="${(g.pct ?? 0).toFixed(1)}"></i></span><span class="num">${g.text}</span>`,
  )}</div>`;
const replayBtn = (e) => h`<button type="button" class="btn small ghost" data-act="replay" data-id="${e.id}" data-fk="${"r" + e.id}">${t("replay")}</button>`;
function eventRow(e, withReplay = true) {
  known.set(e.id, e);
  return h`<div class="ev ${e.player_id}"><span class="t mono">${atTime(Date.parse(e.real_timestamp))}</span><span class="ic">${kindIcon(e.type)}</span><span><b>${kindName(e.type)}</b><small>${[ship(e), pname(e.player_id), e.body].filter(Boolean).join(" · ")}${e.reverted ? " · " + t("revertedAttempt") : ""}</small></span>${withReplay ? replayBtn(e) : ""}</div>`;
}
// The demo carries the drawing inline. One blob serves every frame that shows it.
const art = (() => {
  if (!packet?.illustration) return "/assets/press/kerbin.jpg";
  const raw = atob(packet.illustration.split(",")[1]),
    bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return URL.createObjectURL(new Blob([bytes], { type: "image/jpeg" }));
})();
// A message given as a function is written again after a language switch.
let noticeText = null;
function notice(msg, tone = "warn") {
  noticeText = typeof msg === "function" ? msg : null;
  if (noticeText) msg = noticeText();
  $("notice").textContent = msg;
  $("notice").className = tone;
  $("notice").hidden = !msg;
}
const articleText = (a) => (lang === "en" && a.en ? a.en : a);

/* ---------- top bar ---------- */
function drawTop() {
  const demo = nowData?.source === "demo" || !!packet;
  put($("mode"), nowData ? (demo ? t("demoBadge") : t("privateBadge")) : t("connecting"));
  $("mode").className = "mode" + (nowData ? (demo ? " demo" : " private") : "");
  // Pilots have independent game clocks. Operator mode uses the pinned pilot's clock.
  const pinned = view === "broadcast" && operatorPilot && broadcastPilot();
  let best = null;
  for (const [id, row] of Object.entries(nowData?.players || {})) {
    if (pinned && (id !== pinned || stateOf(row) !== "online")) continue;
    const ut = row.sample?.game_ut;
    if (Number.isFinite(ut) && (!best || (age(row) ?? 1e9) < (age(best.row) ?? 1e9))) best = { id, row, ut };
  }
  $("clock").hidden = !best;
  if (best) {
    put($("clock-day"), kerbinDate(best.ut));
    put($("clock-ut"), t("clockUt", pname(best.id), fmt(best.ut)));
  }
  setHTML(
    $("crew"),
    h`${PLAYERS.map((id) => {
      const row = nowData?.players[id];
      const st = row ? stateOf(row) : "offline";
      return h`<span class="chip ${id} is-${st}" title="${t("s." + st)}"><i></i>${pname(id)}</span>`;
    })}`,
  );
}

/* ---------- overview ---------- */
let story = null, storyFailed = false, storyOpen = false;
async function loadEvening() {
  try {
    story = packet ? archive?.evening || null : await get("/api/v1/evening");
    storyFailed = false;
  } catch {
    storyFailed = true;
  }
  if ((view === "overview" || view === "broadcast") && nowData) drawView();
}
// Until the server has answered, nobody can say that a pilot has never flown.
const noFlightTitle = () => (story ? t("noFlightEver") : "…");
function pilotCard(id) {
  const row = nowData?.players[id];
  if (!row) return "";
  const link = linkOf(row), phase = phaseOf(row), last = latestOf(id), fly = inFlight(row);
  const title = fly || link === "lost" ? ship(row.sample) : link === "waiting" ? t("waitingFlight") : last ? ship(last.e) : noFlightTitle();
  const button = fly || link === "lost"
    ? h`<button type="button" class="btn${fly ? " op-watch" : " ghost"}" data-act="watch" data-p="${id}" data-fk="${"watch" + id}">${fly ? t("watchFlight", id) : t("signalDetails")}</button>`
    : last ? h`<button type="button" class="btn ghost" data-act="replay" data-id="${last.e.id}" data-fk="${"last" + id}" aria-label="${t("replayOf", ship(last.e))}">${t("replay")}</button>` : "";
  return h`<article class="panel pilot ${id} is-${link}"><div>
    <div class="name"><b class="pc">${pname(id)}</b> ${signal(row)}</div><h3>${title}</h3>
    ${fly ? h`<div class="vs"><span class="phase">${phaseLabel(row, phase)}</span> ${row.sample.body || ""}</div>
      <div class="kv">${hero(row, phase).slice(0, 2).map((r) => reading({ ...r, sub: "" }))}</div>`
    : link === "lost" ? h`<p class="subtle">${t("lostText", span(age(row)), lastReading(row))}</p>`
    : h`<p class="subtle">${last ? t("lastWas", last.text) : story ? t("firstRecord") : ""}</p>`}
  </div>${button}</article>`;
}
const lastReading = (row) => {
  const p = parts(row);
  return p.ground.value === "—" ? "" : [p.ground, p.climb].filter((r) => r.value !== "—").map((r) => r.label.toLowerCase() + " " + words(r)).join(", ");
};
let pilotStats = null, pilotStatsPending = false, pilotStatsError = false, pilotStatsRequest = 0;
const pilotStatsPanel = $("pilot-stats"), pilotStatsPeriod = $("pilot-stats-period");
async function loadPilotStats() {
  const request = ++pilotStatsRequest, period = pilotStatsPeriod.value;
  pilotStats = null;
  pilotStatsPending = true;
  pilotStatsError = false;
  drawPilotStats();
  try {
    const data = packet ? archive?.pilot_statistics?.[period] : await get("/api/v1/pilot-statistics?period=" + period);
    if (request === pilotStatsRequest) pilotStats = data;
  } catch {
    if (request === pilotStatsRequest) pilotStatsError = true;
  } finally {
    if (request === pilotStatsRequest) {
      pilotStatsPending = false;
      drawPilotStats();
    }
  }
}
pilotStatsPanel.addEventListener("toggle", () => { if (pilotStatsPanel.open) loadPilotStats(); });
pilotStatsPeriod.addEventListener("change", loadPilotStats);
$("pilot-stats-refresh").addEventListener("click", loadPilotStats);

function drawPilotStats() {
  if (!pilotStatsPanel.open) return;
  const panel = $("pilot-stats-content"),
    data = packet ? archive?.pilot_statistics?.[pilotStatsPeriod.value] : pilotStats;
  if (!data?.recorded) {
    const message = t(pilotStatsPending ? "pilotStatsLoading" : pilotStatsError ? "pilotStatsError" : "pilotStatsNoData");
    if (changed("pilot-stats-content", message)) put(panel, message);
    return;
  }
  const numbers = (n) => n == null ? "—" : nf(n, Number.isInteger(n) ? 0 : 1);
  const eventCount = (kind) => (p) => numbers(p.counts[kind] || 0);
  const total = PLAYERS.reduce((n, id) => n + (data.pilots[id].counts.launch || 0), 0);
  const rows = [
    ["pilotStatsLaunches", eventCount("launch")],
    ["pilotStatsLaunchShare", (p) => total ? numbers(Math.round(1000 * (p.counts.launch || 0) / total) / 10) + "%" : "—"],
    ["pilotStatsOrbits", eventCount("orbit")], ["pilotStatsLandings", eventCount("landing")],
    ["pilotStatsSplash", eventCount("splashdown")],
    ...(data.dockings ? [["pilotStatsDock", eventCount("docking")]] : []),
    ["pilotStatsCrashes", eventCount("crash")],
    ["pilotStatsReverts", (p) => numbers(p.reverted)], ["pilotStatsVisits", (p) => numbers(p.visited)],
    ["pilotStatsBadges", (p) => numbers(p.badges)], ["pilotStatsScience", (p) => numbers(p.science_points)],
    ["pilotStatsExperiments", (p) => numbers(p.experiments)],
    ...[["pilotStatsSoft", "softest"], ["pilotStatsHard", "hardest"]].map(([key, k]) => [key, (p) =>
      p[k] ? h`<b>${nf(p[k].speed, 1)} m/s</b><small>${p[k].vessel || ""}</small>` : "—"]),
  ];
  const output = h`<table>
    <thead><tr><th scope="col">${t("pilotStatsMeasure")}</th>${PLAYERS.map((id) =>
      h`<th scope="col" class="${id}"><span class="pc">${pname(id)}</span></th>`)}</tr></thead>
    <tbody>${rows.map(([key, value]) => h`<tr><th scope="row">${t(key)}</th>${PLAYERS.map((id) =>
      h`<td class="${id}">${value(data.pilots[id])}</td>`)}</tr>`)}</tbody></table>`;
  if (changed("pilot-stats-content", output)) setHTML(panel, output);
}

const craftPanel = $("craft-lineage");
let craftFamilies = null, craftFailed = false;
craftPanel.addEventListener("toggle", async () => {
  if (!craftPanel.open) return;
  craftFailed = false;
  if (!packet) {
    craftFamilies = null;
    drawCraftFamilies();
    try { craftFamilies = await get("/api/v1/craft-lineage"); }
    catch { craftFailed = true; }
  }
  drawCraftFamilies();
});

function drawCraftFamilies() {
  if (!craftPanel.open) return;
  const groups = packet ? archive?.craft_families || [] : craftFamilies;
  const panel = $("craft-lineage-content");
  if (!groups?.length) {
    const message = groups ? "craftEmpty" : craftFailed ? "craftError" : "craftPending";
    const output = h`<p class="subtle">${t(message)}</p>`;
    if (changed("craft-lineage", output)) setHTML(panel, output);
    return;
  }
  const tree = (nodes, parent = null) => h`<ul>${nodes.filter((v) => v.parent === parent).map((v) => h`<li>
    <strong>${v.name}</strong> <span class="subtle">${v.trial_only ? t("craftTrial") : kindName(v.last_kind)}${v.last_body ? " · " + v.last_body : ""}</span>
    ${v.parent_inferred ? h`<small>${t("craftNumbering")}</small>` : ""}
    ${!v.parent && v.declared_parent ? h`<small>${t("craftFrom")} ${v.declared_parent}</small>` : ""}
    ${v.plan ? h`<p class="craft-plan">${v.plan}</p>` : ""}
    ${nodes.some((child) => child.parent === v.key) ? tree(nodes, v.key) : ""}
  </li>`)} </ul>`;
  const output = h`${groups.map((g) => h`<section class="craft-family">
    <h3>${g.family} <span class="subtle">· ${pname(g.player_id)}</span></h3>
    ${g.versions.every((v) => v.inferred) ? h`<small>${t("craftGuess")}</small>` : ""}
    ${tree(g.versions)}
  </section>`)}`;
  if (changed("craft-lineage", output)) setHTML(panel, output);
}

function drawOverview() {
  drawPilotStats();
  drawCraftFamilies();
  const op = operation(), away = allOffline(), over = away && !!story?.start && !story.waiting;
  // While somebody flies the pilots lead. Afterwards the evening does.
  const order = over ? ["ov-session", "ov-next", "ov-crew"] : story?.start ? ["ov-crew", "ov-session", "ov-next"] : ["ov-crew", "ov-next", "ov-session"];
  if (changed("ov-order", order)) {
    const active = document.activeElement;
    $("ov").prepend(...order.map($));
    if ($("ov").contains(active)) active.focus({ preventScroll: true });
  }
  drawAway(away);
  setHTML($("ov-crew"), h`${PLAYERS.map(pilotCard)}`);
  drawSession();
  drawMissionCard();
  fit($("ov-map"), (W, H) => mapSVG(W, H, op?.id || followed, "system", true));
  const looks = Object.values(nowData?.players || {}).filter((row) => row.sample?.body).map(stateOf);
  setHTML($("ov-legend"), h`${looks.includes("online") ? tag("live", t("tagLive")) : ""}${looks.some((s) => s !== "online") ? tag("stale", t("tagStale")) : ""}${tag("schem", t("tagSchematic"))}`);
  const visibleEvents = away && since ? feed.filter((e) => Date.parse(e.real_timestamp) <= since) : feed;
  $("ov-events").parentElement.hidden = away && !!since && !visibleEvents.length;
  setHTML($("ov-events"), visibleEvents.length ? h`${visibleEvents.slice(0, 5).map((e) => eventRow(e))}` : h`<p class="empty">${t("noConfirmedDot")}</p>`);
  drawClip();
  drawRecord();
}

/* ---------- the evening ---------- */
// The vessel a pilot flies right now, if this course is its flight.
function liveCourse(course) {
  const row = nowData?.players[course.player_id], s = row?.sample || {};
  if (!row || !(inFlight(row) || linkOf(row) === "lost")) return null;
  const mine = story.flights.filter((f) => f.player_id === course.player_id).at(-1) === course,
    same = course.vessel_id && s.vessel_id ? course.vessel_id === s.vessel_id : course.vessel_name === s.vessel_name;
  return mine && same && course.points.at(-1).kind !== "crash" ? row : null;
}
const roughly = (s) => (s < 60 ? fmt(s, "s") : s < 3600 ? fmt(s / 60, "min") : span(s));
function momentText(m) {
  const e = m.event, v = ship(e), body = e.body, touch = ["landing", "splashdown"].includes(e.type),
    speed = Number.isFinite(e.touchdown_m_s) ? words(velo(e.touchdown_m_s)) : "",
    contact = speed ? t("momSpeed", speed) : t("momNoSpeed"),
    home = !body || body === "Kerbin";
  let title, text, named = null;
  if (m.kind === "crash") {
    const a = e.analysis || {}, hit = Number.isFinite(a.impact_m_s) && { terrain: "momHitGround", water: "momHitWater" }[a.cause];
    title = t("momCrash", v);
    text = (hit ? t(hit, fmt(a.impact_m_s, "m/s")) : t("momLost")) + (m.launched_at ? " " + t("momAfterLaunch", roughly(m.at - m.launched_at)) : "");
  } else if (touch) {
    const way = m.orbit_at ? t("momOrbitThen", hhmm(m.orbit_at * 1000), e.type, hhmm(m.at * 1000)) + " " : "";
    if (m.comeback) {
      title = t("momBack", pname(e.player_id), e.type);
      text = t("momBackText", v) + " " + contact;
    } else {
      named = m.kind !== "return" && home ? m.badges[0] : null;
      title = named ? named.name[lang] : m.kind === "return" ? t("momReturn", v) : t("momTouch", v, e.type, body);
      text = (named ? t("momTouch", v, e.type, body) + ". " : way) + contact;
    }
  } else if (m.kind === "docking") {
    title = t("momDocking", v);
    text = e.other_vessel ? t("momDockedWith", e.other_vessel) : "";
  } else if (m.kind === "flyby") {
    title = t("momFlyby", v, body);
    text = "";
  } else {
    const course = story.flights.find((f) => f.player_id === e.player_id && f.points.some((p) => p.at === m.at)),
      row = course && liveCourse(course);
    title = t("momOrbit", v, body);
    text = row && inFlight(row) ? t("momStillUp") : t("momUnknownEnd");
  }
  const rest = m.badges.filter((b) => b !== named);
  return { title, text, badge: rest.length ? t("momBadges", rest.slice(0, 2).map((b) => b.name[lang]).join(", "), Math.max(0, rest.length - 2)) : "", named };
}
function momentPicture(m, named) {
  const photo = eventPhotoUrl(m.event);
  if (photo) return h`<div class="mom-pic"><img src="${photo}" alt="${t("flightPhoto") + ": " + ship(m.event)}" loading="lazy"></div>`;
  // The drawing of a lander shows another world, so a landing at home gets its badge instead.
  if (m.kind === "crash" || m.kind === "docking") return h`<div class="mom-pic mark-${m.kind}">${kindIcon(m.kind)}</div>`;
  if (named || (m.event.type === "landing" && m.event.body === "Kerbin" && (m.kind === "landing" || m.comeback))) return h`<div class="mom-pic mark-badge">${icon("history")}</div>`;
  return h`<div class="mom-pic">${crop(["orbit", "flyby"].includes(m.kind) || (m.kind === "return" && !m.comeback) ? "orbit" : m.event.type, "")}</div>`;
}
function momentCard(m) {
  const e = m.event;
  if (!known.has(e.id)) known.set(e.id, e);
  const { title, text, badge, named } = momentText(m);
  return h`<li class="mom ${e.player_id}">${momentPicture(m, named)}<div class="mom-body">
    <p class="mom-when"><span class="num">${hhmm(m.at * 1000)}</span> <b class="pc">${pname(e.player_id)}</b></p>
    <h3>${title}</h3><p class="mom-text">${text}</p>${badge ? h`<p class="mom-badge">${badge}</p>` : ""}
    <div class="act"><button type="button" class="btn small ghost" data-act="replay" data-id="${e.id}" data-fk="${"mr" + e.id}" aria-label="${t("replayOf", title)}">${t("replay")}</button>${
      m.issue ? h`<button type="button" class="btn small ghost" data-act="press" data-id="${e.id}" data-fk="${"mi" + e.id}">${t("paperNo", m.issue)}</button>` : ""}</div></div></li>`;
}
const LEVEL = { orbit: 1, docking: 1, undocking: 1, flyby: 1 };
function curveSVG(W, H) {
  if (W < 160 || H < 80 || !story?.flights.length) return h``;
  const small = W < 560, left = small ? 8 : 100, right = W - (small ? 14 : 24), top = 34, ground = H - 32;
  const points = story.flights.flatMap((f) => f.points.map((p) => p.at)), first = Math.min(story.start, ...points),
    running = !!story.active && !story.waiting, last = Math.max(...points, ...story.reverted.map((r) => r.at), ...(running ? [realNow() / 1000] : [])),
    pad = Math.max(3, (last - first) * .03),
    X = (at) => left + ((at - first + pad) / (last - first + pad * 2)) * (right - left),
    Y = (kind) => (LEVEL[kind] ? top : ground), n = (x) => x.toFixed(1);
  const out = [h`<line class="grid" x1="${left}" x2="${right}" y1="${top}" y2="${top}" stroke-dasharray="3 5"/><line class="grid" x1="${left}" x2="${right}" y1="${ground}" y2="${ground}"/>`];
  out.push(small ? h`<text x="0" y="${top - 13}">${t("curveOrbit")}</text>`
    : h`<text x="0" y="${top + 4}">${t("curveOrbit")}</text><text x="0" y="${ground + 4}">${t("curveGround")}</text>`);
  // A time is printed only where it fits. The cards below carry every one that matters.
  const taken = { up: small ? [20] : [], down: [] };
  const time = (x, at, up) => {
    const row = taken[up ? "up" : "down"], cx = Math.max(20, Math.min(W - 20, x));
    if (row.some((other) => Math.abs(other - cx) < 46)) return;
    row.push(cx);
    out.push(h`<text x="${n(cx)}" y="${up ? top - 13 : ground + 22}" text-anchor="middle">${hhmm(at * 1000)}</text>`);
  };
  if (!small) for (const r of story.reverted) out.push(h`<circle class="undone" cx="${n(X(r.at))}" cy="${ground}" r="4.5"/>`);
  for (const f of story.flights) {
    const row = running ? liveCourse(f) : null, pts = f.points.map((p) => ({ x: X(p.at), y: Y(p.kind), ...p }));
    let d = `M${n(pts[0].x)} ${pts[0].y}`;
    const join = (a, b) => {
      const w = b.x - a.x;
      if (a.y === b.y && a.y === top) return `H${n(b.x)}`;
      if (a.y === b.y) return `Q${n(a.x + w / 2)} ${n(a.y - Math.min(70, 26 + w * .3))} ${n(b.x)} ${b.y}`;
      if (a.y > b.y) return `C${n(a.x + w * .35)} ${n(a.y - (a.y - b.y) * .4)} ${n(a.x + w * .5)} ${b.y} ${n(b.x)} ${b.y}`;
      const turn = a.x + w * .7;
      return `H${n(turn)}C${n(turn + (b.x - turn) * .6)} ${a.y} ${n(b.x)} ${n(a.y + (b.y - a.y) * .5)} ${n(b.x)} ${b.y}`;
    };
    for (let i = 1; i < pts.length; i++) d += join(pts[i - 1], pts[i]);
    let end = null;
    if (row) {
      const ph = phaseOf(row), at = pts.at(-1);
      end = { x: X(last), y: ph === "orbit" ? top : ["pad", "touchdown", "surface"].includes(ph) ? ground
        : ground - (ground - top) * (f.player_id === "p1" ? .62 : .34) };
      d += end.x - at.x < 2 ? "" : end.y === at.y ? `H${n(end.x)}` : join(at, end);
    }
    out.push(h`<path class="course ${f.player_id}${row && linkOf(row) !== "live" ? " unsure" : ""}" d="${d}"/>`);
    for (const p of pts) {
      if (p.kind === "launch") continue;
      out.push(p.kind === "crash" ? h`<path class="wreck" d="M${n(p.x - 7)} ${p.y - 7}l14 14m0-14l-14 14"/>`
        : h`<circle class="stop ${f.player_id}" cx="${n(p.x)}" cy="${p.y}" r="6"/>`);
      time(p.x, p.at, p.y === top);
    }
    if (end) out.push(h`<circle class="stop now ${f.player_id}" cx="${n(end.x)}" cy="${n(end.y)}" r="7"/>`);
  }
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${t("sesCurve")}">${out}</svg>`;
}
function drawSession() {
  const s = story, has = !!s?.start, running = has && s.active && !s.waiting;
  const at = (x) => x * 1000, evening = has && (new Date(at(s.end)).getHours() >= 18 || new Date(at(s.end)).getHours() < 6);
  $("ov-session-note").hidden = !(has && s.waiting);
  put($("ov-session-note"), t("sesWaitingNote"));
  put($("ov-session-title"), !s ? t(storyFailed ? "sesError" : "sesLoading") : !has ? t(s.active ? "sesFirst" : "sesEmpty")
    : s.waiting ? t("sesPrevious") : running ? t("sesTonight") : t(evening ? "sesEvening" : "sesOver"));
  const date = (x) => new Date(at(x)).toLocaleDateString(loc(), { day: "numeric", month: "long" });
  put($("ov-session-time"), !has ? "" : running ? t("sesSince", atTime(at(s.start)))
    : date(s.start) === date(s.end) ? `${date(s.end)}, ${hhmm(at(s.start))}–${hhmm(at(s.end))}` : `${date(s.start)}, ${hhmm(at(s.start))} – ${date(s.end)}, ${hhmm(at(s.end))}`);
  const text = s && !has ? t("sesEmptyText") : has && !s.moments.length ? t("sesNoMoments") : "";
  put($("ov-session-text"), text);
  $("ov-session-text").hidden = !text;
  $("ov-curve").hidden = !s?.flights.length;
  if (s?.flights.length) fit($("ov-curve"), curveSVG);
  $("ov-moments").className = "moments n" + (s?.moments.length || 0);
  setHTML($("ov-moments"), h`${(s?.moments || []).map(momentCard)}`);
  const duel = s?.softest;
  $("ov-duel").hidden = !duel;
  if (duel) {
    const speed = (id) => words(velo(duel.speeds[id])), other = PLAYERS.find((id) => id !== duel.winner);
    setHTML($("ov-duel"), duel.winner ? h`<b>${t("duelWon")} <span class="${duel.winner} pc">${pname(duel.winner)}</span></b>, ${speed(duel.winner)}. ${pname(other)}: ${speed(other)}.` : h`<b>${t("duelDraw", speed("p1"))}</b>`);
  }
  const counts = ["orbit", "splashdown", "landing", "docking", "flyby", "crash"].map((k) => [k, s?.tally[k]]).concat([["badge", s?.badges]]).filter(([, n]) => n);
  $("ov-tally").hidden = !has;
  setHTML($("ov-tally"), h`${counts.map(([k, n]) => h`<span><b class="num">${n}</b> ${t("n." + k, n)}</span>`)}${s?.reverted.length
    ? h`<button type="button" class="link" data-act="story-reverted" data-fk="story-reverted" aria-expanded="${String(storyOpen)}">${storyOpen ? t("sesHideReverted") : t("sesReverted", s.reverted.length)}</button>
      ${storyOpen ? h`<ul class="undone-list">${s.reverted.map((r) => h`<li>${hhmm(at(r.at))} <b>${r.vessel_name || t("vesselFallback")}</b>, ${pname(r.player_id)}</li>`)}</ul>` : ""}` : ""}`);
}
function drawAway(away) {
  const box = $("away");
  box.hidden = !away || !archive || !feed.length;
  if (box.hidden) return;
  const fresh2 = since ? feed.filter((e) => Date.parse(e.real_timestamp) > since) : [];
  const latest = {};
  for (const v of archive.vessels) if (!latest[v.player_id]) latest[v.player_id] = v;
  setHTML(
    box,
    h`<div class="awayhead"><h2>${since ? t("away") : t("awayFirst")}</h2>${since ? h`<span class="lbl">${t("awaySince", when(since))}</span>` : ""}<span class="awaycount">${since ? t(archive.has_more && fresh2.length === feed.length ? "awayAtLeast" : "awayCount", fresh2.length) : ""}</span></div>
    <p class="subtle">${t("bothOffline")}</p>
    <div class="awaygrid">
      <div class="awayevents">${fresh2.length ? h`${awayTally(fresh2)}${awayStory(fresh2, false)}${fresh2.slice(0, 2).map((e) => eventRow(e))}` : h`<p class="subtle">${t(since ? "awayNone" : "awayFirstNone")}</p>${awayStory(null, true)}`}</div>
      <div class="awayside">
        <h3 class="lbl">${t("lastSeenAt")}</h3>
        ${PLAYERS.map((id) => {
          const v = latest[id];
          return h`<div class="seen ${id}"><b class="pc">${pname(id)}</b><span>${v ? [v.vessel_name, v.body, sitName(v.situation), agoText(Date.parse(v.observed_at_utc))].filter(Boolean).join(" · ") : t("noObservation")}</span></div>`;
        })}
        <div class="act"><button type="button" class="btn" data-go="missions">${icon("missions")} ${t("missionsLink")}</button><button type="button" class="btn ghost" data-go="history">${t("historyLink")}</button><button type="button" class="btn ghost" data-go="news">${t("newsLink")}</button></div>
      </div>
    </div>`,
  );
}
// What the break added up to, by kind of event: facts only.
function awayTally(events) {
  // A chip opens the Chronicle filtered by kind, so only kinds the filter offers get one.
  const filterable = new Set([...$("kind").options].map((o) => o.value).filter(Boolean));
  const counts = new Map();
  for (const e of events) if (e.type !== "staging" && filterable.has(e.type)) counts.set(e.type, (counts.get(e.type) || 0) + 1);
  if (!counts.size) return "";
  return h`<div class="tally"><span class="lbl">${t("awayTally")}</span>${[...counts].map(
    ([k, n]) => h`<button type="button" class="tallychip${k === "crash" ? " bad" : ""}" data-act="kind-history" data-kind="${k}" data-fk="${"tally" + k}">${kindIcon(k)}${kindName(k)} <b>×${n}</b></button>`,
  )}</div>`;
}
// One newspaper column worth reading: the newest one of the break, or, when
// nothing happened, one picked from the archive for the day.
function awayStory(events, archived) {
  const live = (archive?.articles || []).filter((a) => archive.events.some((e) => e.id === a.event_id && !e.reverted));
  let pool = events ? live.filter((a) => events.some((e) => e.id === a.event_id)) : live;
  if (!pool.length) return "";
  const times = pool.filter((a) => a.editorial_voice === "The Kerbin Times");
  if (times.length) pool = times;
  // The break's headline is its biggest story: the desk's own tier decides, then the newest.
  const rank = (x) => ["special", "feature", "news", "brief"].indexOf(x.tier) >>> 0;
  const a = archived ? pool[Math.floor(Date.now() / 86400000) % pool.length] : pool.reduce((best, x) => (rank(x) < rank(best) ? x : best));
  const e = archive.events.find((x) => x.id === a.event_id);
  known.set(e.id, e);
  const text = articleText(a);
  return h`<article class="awaystory">
    <span class="lbl">${archived ? t("awayArchive") : t("awayHeadline")}</span>
    <div class="mast">${a.editorial_voice}<small>${t("t.satire")}</small></div>
    <h3>${text.satire}</h3>
    <p class="subtle">${[kindName(e.type), ship(e), pname(e.player_id), day(e.real_timestamp)].join(" · ")}</p>
    <div class="act"><button type="button" class="btn small" data-act="press" data-id="${e.id}" data-fk="${"as" + e.id}">${t("readInPaper")}</button>${replayBtn(e)}</div>
    ${archived ? h`<small class="subtle">${t("awayArchiveNote")}</small>` : ""}
  </article>`;
}
function drawMissionCard() {
  const m = mission?.mission,
    goal = missionOptions()[0],
    steps = m ? missionSteps(m) : goal?.steps || [],
    done = steps.filter((step) => step.event).length,
    total = steps.length,
    frac = m ? done / total : 0,
    C = 2 * Math.PI * 22;
  const status = !mission
    ? t("mReading")
    : packet
      ? m
        ? t("mSample")
        : t("mPreview")
      : m?.complete
        ? t("mComplete")
        : m
          ? t("mInProgress")
          : missionOptions().some((g) => g.can_start)
            ? t("mReady")
            : t("mWaitHost");
  for (const host of [$("ov-mission"), $("bc-mission")]) setHTML(
    host,
    h`<svg class="ring" viewBox="0 0 54 54" aria-hidden="true"><circle cx="27" cy="27" r="22" class="ringbg"/><circle cx="27" cy="27" r="22" class="ringfg" stroke-dasharray="${(C * frac).toFixed(1)} ${C.toFixed(1)}" transform="rotate(-90 27 27)"/><text x="27" y="32" text-anchor="middle">${done}/${total}</text></svg>
    <div><b>${m ? t("missionLabel") + ": " + missionTitle(m.kind) : t("missionsTitle")}</b><span class="subtle">${status}${m ? " · " + steps.map((step) => pname(step.player) + " " + (step.event ? "✓" : "○")).join(", ") : ""}</span></div>
    <button type="button" class="btn small ghost" data-go="missions" data-fk="mopen">${t("mOpen")}</button>`,
  );
}
function drawClip() {
  const articles = archive?.articles.filter((a) => archive.events.some((e) => e.id === a.event_id && !e.reverted));
  const highlighted = !$("away").hidden ? $("away").querySelector(".awaystory [data-act='press']")?.dataset.id : null;
  const available = articles?.filter((a) => a.event_id !== highlighted);
  const a = available?.find((x) => x.editorial_voice === "The Kerbin Times") || available?.[0];
  $("ov-press").parentElement.hidden = !!highlighted && !a;
  if (!a) return setHTML($("ov-press"), h`<p class="empty">${t("firstEdition")}</p>`);
  const e = archive.events.find((x) => x.id === a.event_id) || a.facts,
    text = articleText(a);
  setHTML(
    $("ov-press"),
    h`<article class="clip" data-act="press" data-id="${a.event_id}"><div><div class="mast">${a.editorial_voice}<small>${t("t.satire")}</small></div><h3>${text.satire}</h3><p>${text.paragraphs[0]}</p></div>${crop(e.type, t("cap." + e.type), "clippic")}</article>`,
  );
}
function drawRecord() {
  if (!archive) return;
  const any = (archive.totals || []).length;
  const soft = archive.events.filter((e) => !e.reverted && e.type === "landing" && Number.isFinite(e.touchdown_m_s)).sort((a, b) => a.touchdown_m_s - b.touchdown_m_s)[0];
  setHTML(
    $("ov-record"),
    any
      ? h`${safetyBoard()}<div class="ach">${[
          reading({ label: t("launches"), value: String(total("launch")), unit: "", sub: t("allTime") }),
          reading({ label: t("orbits"), value: String(total("orbit")), unit: "" }),
          reading({ label: t("landings"), value: String(total("landing")), unit: "" }),
          reading({ label: t("splashdowns"), value: String(total("splashdown")), unit: "" }),
          // The softest landing is looked up among the entries loaded, so it says so.
          soft ? reading({ label: t("softest"), ...velo(soft.touchdown_m_s), sub: pname(soft.player_id) + " · " + ship(soft) + " · " + t("recentEntries") }) : "",
        ]}</div>
        ${passport()}`
      : h`${safetyBoard()}<p class="empty">${t("noRecords")}</p>${passport()}`,
  );
}
const total = (kind) => (archive?.totals || []).filter((r) => r.kind === kind).reduce((n, r) => n + r.n, 0);

/* ---------- Fun Lab: the safety board ---------- */
// A factory-floor sign: days since the last confirmed crash. The number and the
// line under it are chronicle facts; the quip below is the paper's satire.
function safetyBoard() {
  if (!archive) return "";
  const crashes = total("crash"),
    started = (archive.totals || []).length > 0,
    last = crashes ? archive.last_crash : null;
  const days = last ? Math.max(0, Math.floor((realNow() - Date.parse(last.real_timestamp)) / 86400000)) : null;
  const quips = t("safetyQuip");
  const quip = !started ? "" : !crashes ? t("safetyClean") : days === 0 ? t("safetyToday") : quips[Math.floor(Date.now() / 86400000) % quips.length];
  const digits = !started ? "—" : !crashes ? "0" : days === null ? "—" : String(days);
  return h`<figure class="safety${crashes && days === 0 ? " reset" : ""}">
    <figcaption class="safety-head">${t("safetyHead")}</figcaption>
    <div class="safety-count"><b class="safety-digits num">${digits}</b><span>${!started ? t("safetyWaiting") : crashes ? days === null ? t("safetyFact") : t("safetyDays", days) : t("safetyNone")}</span></div>
    ${crashes
      ? h`<p class="safety-fact"><span class="lbl">${t("safetyFact")}</span> ${last ? t("safetyLast", ship(last), pname(last.player_id), day(last.real_timestamp)) + " · " : ""}${t("safetyCount", crashes)}</p>`
      : ""}
    ${last ? h`<small class="safety-time">${t("realDays")}</small>` : ""}
    ${quip ? h`<p class="safety-quip">${quip}</p>` : ""}
  </figure>`;
}

/* ---------- Fun Lab: the agency passport ---------- */
const VISA_ORDER = ["landing", "splashdown", "orbit", "flyby", "crash"];
let passportOwner = "";
function passport() {
  const rows = archive?.passport || (packet ? (archive?.events || []).filter((e) => !e.reverted).map((e) => ({
    body: e.body, kind: e.type, player: e.player_id, event_id: e.id, ts: Date.parse(e.real_timestamp) / 1000, vessel: e.vessel_name,
  })) : []);
  const groups = new Map(), earlier = new Map();
  for (const row of [...rows].sort((a, b) => a.ts - b.ts)) {
    if (!VISA_ORDER.includes(row.kind)) continue;
    if (passportOwner && row.player !== passportOwner) continue;
    const bucket = row.verified === false ? earlier : groups;
    if (!bucket.has(row.body)) bucket.set(row.body, new Map());
    const kinds = bucket.get(row.body);
    if (!kinds.has(row.kind)) kinds.set(row.kind, row);
  }
  const stamps = (entries) => h`<div class="visas">${[...entries].map(([body, kinds]) => {
    const ordered = VISA_ORDER.flatMap((kind) => kinds.has(kind) ? [kinds.get(kind)] : []);
    const accident = ordered.every((row) => row.kind === "crash");
    return h`<section class="visa${accident ? " unplanned" : ""}"><b>${body}</b>${ordered.map((row) => {
      const ts = Number.isFinite(row.ts) ? row.ts * 1000 : Date.parse(row.ts);
      if (row.event_id && !known.has(row.event_id)) known.set(row.event_id, {
        id: row.event_id, type: row.kind, player_id: row.player, body, vessel_name: row.vessel,
        real_timestamp: Number.isFinite(ts) ? new Date(ts).toISOString() : "",
      });
      return h`<div class="visa-entry"><small class="${row.kind === "crash" ? "visa-crash" : ""}">${[
        kindName(row.kind), pname(row.player), Number.isFinite(ts) ? shortDay(ts) : "",
      ].filter(Boolean).join(" · ")}</small>${row.event_id ? replayBtn({ id: row.event_id }) : ""}</div>`;
    })}</section>`;
  })}</div>`;
  return h`<div class="passport"><span class="lbl" id="passport-title">${t("passport")}</span>
    <div class="passport-filters" role="group" aria-labelledby="passport-title">${["", ...PLAYERS].map((id) => h`
      <button type="button" class="btn small ghost ${id}" data-act="passport-owner" data-p="${id}" data-fk="passport-${id}" aria-pressed="${String(id === passportOwner)}">${id ? pname(id) : t("passportAgency")}</button>`)}</div>
    ${groups.size ? h`${stamps(groups)}<small class="subtle">${t("passportScope")}</small>` : h`<p class="subtle">${t("passportEmpty")}</p>`}
    ${earlier.size ? h`<details class="passport-legacy"><summary>${t("passportEarlier")}</summary>${stamps(earlier)}</details>`
      : !packet && !archive?.passport && archive?.bodies?.length ? h`<small class="subtle passport-legacy">${t("passportLegacy")}</small>` : ""}
  </div>`;
}

/* ---------- tracker ---------- */
function autoZoom(row) {
  const phase = phaseOf(row);
  return ["landing", "touchdown", "surface", "pad"].includes(phase) ? "surface" : "orbit";
}
/* ---------- the atlas map (atlas/*.js) ---------- */
let atlas = null,
  atlasFollowed = null;
const ON_GROUND = new Set(["LANDED", "SPLASHED", "PRELAUNCH"]);
const atlasReady = (() => {
  let ok = null;
  return () => (ok ??= !!(window.Atlas?.mount && document.createElement("canvas").getContext?.("2d")));
})();
// What the atlas draws, all of it already here: the live readings, the chronicle
// and Luna's last snapshot. The atlas asks the server for nothing.
// A player's antenna can be online while sitting on the launchpad. Only flying
// samples are live map contacts, and debris/EVA never become fleet contacts.
const IN_FLIGHT = new Set(["FLYING", "SUB_ORBITAL", "ORBITING", "ESCAPING", "DOCKED"]);
const IN_ORBIT = new Set(["ORBITING", "DOCKED"]);
const SPACE_TYPES = new Set(["ship", "plane", "station", "relay", "satellite", "probe", "lander"]);
let trackingPilot = "";
let contractLayer = false;
const pinnedContracts = new Map(), planReceivedAt = new Map();
const contractPilot = () => trackingPilot || followed;

function contractsFor(pilot) {
  if (packet) return packet.contracts?.[pilot] || [];
  const plan = flightPlans.get(pilot), sample = nowData?.players[pilot]?.sample;
  if (!plan || !sample || Date.now() - planReceivedAt.get(pilot) > 14000) return null;
  const matches = sample.vessel_id ? sample.vessel_id === plan.active.id
    : sample.vessel_name === plan.active.name && sample.body === plan.active.body;
  return matches ? plan.contracts : null;
}

function pinnedContract() {
  if (!contractLayer) return null;
  const pilot = contractPilot();
  return contractsFor(pilot)?.find((item) => item.id === pinnedContracts.get(pilot)) || null;
}

function drawContractPanel() {
  if (!contractLayer) return;
  const pilot = contractPilot(), options = contractsFor(pilot), target = pinnedContract();
  const choice = $("tr-contract-select"), detail = $("tr-contract-details");
  $("tr-contract-focus").hidden = !target || !atlasReady() || !window.Atlas.catalog("stock").known(target.body);
  const choices = h`<option value="">${t("contractChoose")}</option>${(options || []).map((item) =>
    h`<option value="${item.id}">${[item.company, item.title, item.body].filter(Boolean).join(" · ")}</option>`)}`;
  if (changed("contract-options", choices)) setHTML(choice, choices);
  choice.disabled = !options?.length;
  choice.value = target?.id || "";
  let contents = "";
  if (!options?.length) {
    contents = h`<p class="subtle">${t(options ? "contractEmpty" : "contractUnavailable")}</p>`;
  } else if (target) {
    const row = nowData?.players[pilot], sample = row?.sample;
    const canCompare = (packet || stateOf(row) === "online") && sample?.body === target.body &&
      (!sample.orbit_body || sample.orbit_body === target.body) && !ON_GROUND.has(sample.situation);
    const apsides = canCompare && !(sample.ecc >= 1);
    const incl = (v) => Number.isFinite(v) ? nf(v, 1) + "°" : "—";
    const metrics = [
      [t("contractApsisHigh"), target.ap_m, apsides ? sample.ap_m : null, (m) => words(dist(m))],
      [t("contractApsisLow"), target.pe_m, apsides ? sample.pe_m : null, (m) => words(dist(m))],
      [t("contractInc"), target.inc_deg, canCompare ? sample.inc_deg : null, incl],
    ];
    let plane = null;
    if (canCompare && [sample.inc_deg, sample.lan_deg].every(Number.isFinite)) {
      const rad = Math.PI / 180, a = target.inc_deg * rad, b = sample.inc_deg * rad;
      const cosine = Math.cos(a) * Math.cos(b) + Math.sin(a) * Math.sin(b) *
        Math.cos((target.lan_deg - sample.lan_deg) * rad);
      plane = Math.acos(Math.max(-1, Math.min(1, cosine))) / rad;
    }
    contents = h`<p><b>${target.company || target.title}</b><br><span class="subtle">${pname(pilot)} · ${target.body}</span></p>
      <p class="subtle"><i class="contract-line"></i>${t("contractGoal")}<br>
        <i class="contract-live pc ${pilot}"></i>${t("contractLive")}</p>
      <dl class="facts2">${metrics.map(([label, wanted, live, format]) => h`<div>
        <dt>${label} · ${t("contractGoal")}</dt><dd>${format(wanted)}</dd>
        ${Number.isFinite(live) ? h`<dt>${t("contractDelta")}</dt>
          <dd>${wanted > live ? "+" : ""}${format(wanted - live)}</dd>` : ""}</div>`)}
        ${plane === null ? "" : h`<div><dt>${t("contractPlane")}</dt><dd>${incl(plane)}</dd></div>`}
      </dl>
      ${metrics.some(([, , live]) => Number.isFinite(live)) ? "" : h`<p class="subtle">${sample?.body && sample.body !== target.body
        ? t("contractDifferentBody", target.body) : t("contractNoComparison")}</p>`}
      <p class="subtle">${t("contractGameConfirms")}</p>`;
  }
  if (changed("contract-details", contents)) setHTML(detail, contents);
}

$("tr-contract-toggle").onclick = () => {
  contractLayer = !contractLayer;
  $("tr-contract-toggle").setAttribute("aria-pressed", String(contractLayer));
  $("tr-contract-panel").hidden = !contractLayer;
  if (contractLayer) loadFlightPlan(contractPilot());
  drawTracker();
};
$("tr-contract-select").onchange = (event) => {
  pinnedContracts.set(contractPilot(), event.target.value);
  const contract = pinnedContract();
  if (contract) atlas?.focusBody(contract.body);
  drawTracker();
};
$("tr-contract-focus").onclick = () => {
  const contract = pinnedContract();
  if (contract) atlas?.focusBody(contract.body);
};
function liveContacts() {
  return PLAYERS.filter((id) => {
    const row = nowData?.players[id], s = row?.sample;
    return s?.body && s.quality === "flight" && stateOf(row) === "online" &&
      IN_FLIGHT.has(s.situation) && (!s.vessel_type || SPACE_TYPES.has(s.vessel_type.toLowerCase()));
  });
}
function contactPilot(v, body) {
  const historical = archive?.vessels || [];
  const exact = historical.filter((s) => s.vessel_id && s.vessel_id === v.id);
  if (exact.length) return exact[0].player_id;
  // Older Telemachus clients report names. Only use a unique last pilot for the
  // same name and body. Matching names from both pilots stay unassigned.
  if (!v.name) return null;
  const matching = new Set(historical.filter((s) => !s.vessel_id && s.vessel_name === v.name && s.body === body).map((s) => s.player_id));
  return matching.size === 1 ? [...matching][0] : null;
}
function orbitalContacts() {
  const A = window.Atlas;
  if (!A?.catalog || !A.kepler || luna?.status !== "online") return [];
  const cat = A.catalog("stock"), active = liveContacts().map((id) => nowData.players[id].sample);
  const contacts = [];
  for (const v of luna.vessels || []) {
    if (!SPACE_TYPES.has(String(v.type).toLowerCase())) continue;
    const situation = String(v.situation || "").toUpperCase();
    const body = cat.known(v.body) ? v.body : cat.name(v.referencebody);
    const orbit = A.kepler.fromLuna(v);
    if (!body || !orbit || (situation && !IN_ORBIT.has(situation))) continue;
    const limit = cat.get(body).R + cat.get(body).atm;
    if (orbit.sma * (1 - orbit.ecc) <= limit) continue;
    if (active.some((s) => s.vessel_id && v.id ? s.vessel_id === v.id : s.body === body && s.vessel_name === v.name)) continue;
    contacts.push({ key: "l:" + v.id, name: v.name || t("vesselFallback"), type: A.layerOf(v.type),
      player: contactPilot(v, body), source: "luna", body, situation, orbit, onGround: false,
      lat: v.lat, lon: v.lon, alt: v.alt,
      ageS: Math.max(0, (Date.now() - Date.parse(luna.observed_at)) / 1000) });
  }
  return contacts;
}
function atlasWorld() {
  const A = window.Atlas,
    K = A.kepler,
    cat = A.catalog("stock"),
    css = getComputedStyle($("tr-plot")),
    now = Date.now();
  const color = (id) => {
    const c = css.getPropertyValue("--" + id).trim();
    return /^#[0-9a-f]{6}$/i.test(c) ? c : id === "p2" ? "#ffb020" : "#4da3ff";
  };
  const age = (iso) => {
    const t2 = Date.parse(iso);
    return Number.isFinite(t2) ? Math.max(0, (now - t2) / 1000) : NaN;
  };
  // An orbit only when the reading says which body it is around, and that is the vessel's body.
  const orbitOf = (s) =>
    ON_GROUND.has(s.situation) || (s.orbit_body && s.orbit_body !== s.body) ? null : K.fromSample(s) || K.fromApsides(s, cat.known(s.body) ? cat.get(s.body).R : NaN);
  const visible = packet ? PLAYERS.filter((id) => nowData.players[id]?.sample?.body) : liveContacts();
  const players = visible.filter((id) => !trackingPilot || trackingPilot === id).map((id) => {
    const row = nowData.players[id],
      s = row.sample,
      phase = phaseOf(row);
    return {
      id,
      color: color(id),
      state: stateOf(row),
      vessel: s.vessel_name,
      body: s.body,
      situation: s.situation,
      onGround: ON_GROUND.has(s.situation),
      landing: ["landing", "touchdown", "surface", "pad"].includes(phase),
      lat: s.lat_deg,
      lon: s.lon_deg,
      alt: s.alt_m,
      speed: s.orbit_speed_m_s ?? s.speed_m_s,
      ut: s.game_ut,
      warp: s.warp,
      soiChange: s.soi_change_s,
      orbit: orbitOf(s),
    };
  });
  const fleet = orbitalContacts().filter((o) => !trackingPilot || o.player === trackingPilot);
  const vessels = [];
  const places = (packet ? archive?.places || [] : []).map((p) => ({ id: p.id, player: p.player_id, body: p.body, type: p.type, vessel: p.vessel_name, lat: p.lat_deg, lon: p.lon_deg, ageS: age(p.real_timestamp) }));
  const contract = pinnedContract();
  const targets = contract && cat.known(contract.body) ? [{
    ...contract, key: contract.id, name: contract.title, client: contract.company,
    fictional: Boolean(packet),
  }] : [];
  return {
    lang,
    refId: trackingPilot || followed,
    names: Object.fromEntries(PLAYERS.map((id) => [id, pname(id)])),
    players,
    fleet,
    vessels,
    targets,
    targetManaged: true,
    places,
    bodies: archive?.bodies || [],
    subspaces: luna?.subspaces || [],
    demo: nowData.source === "demo" || !!packet,
  };
}
function drawAtlas() {
  if (!atlas)
    atlas = window.Atlas.mount($("tr-plot"), {
      crumbs: $("tr-crumbs"),
      zoom: $("tr-zoom"),
      tools: $("tr-tools"),
      legend: $("tr-legend"),
      layers: $("tr-layers"),
      onFollow: (id) => {
        if (!nowData?.players[id]) return;
        followed = atlasFollowed = id;
        chosen = true;
        drawView();
      },
    });
  // A pilot picked in the list or the broadcast: the map goes to them.
  const pick = atlasFollowed !== null && followed !== atlasFollowed;
  atlasFollowed = followed;
  atlas.draw(atlasWorld());
  if (pick && !pinnedContract()) atlas.follow();
}
let atlasTab = 'map', scienceData = null, scienceRequest = 0, scienceTarget = null;
const SCI_SITUATIONS = ["SrfLanded", "SrfSplashed", "FlyingLow", "FlyingHigh", "InSpaceLow", "InSpaceHigh"];
const SCI_LABELS = [
  ["Na powierzchni", "Landed"], ["Na wodzie", "Splashed"], ["Niski lot", "Flying low"],
  ["Wysoki lot", "Flying high"], ["Niska przestrzeń", "Space low"], ["Wysoka przestrzeń", "Space high"],
];
function drawScience() {
  const b = $("science-body");
  if (!scienceData) return;
  setHTML(b, h`${scienceData.bodies.map((body) => h`<option value="${body}">${body}</option>`)}`);
  b.value = scienceData.body;
  const biome = $("science-biome");
  const selected = scienceTarget?.biome ?? biome.value;
  const names = [...new Set(scienceData.rows.map((row) => row.biome).filter(Boolean))].sort();
  setHTML(biome, h`<option value="">${t("scienceAllBiomes")}</option>${names.map((name) => h`<option value="${name}">${name}</option>`)}`);
  biome.value = names.includes(selected) ? selected : "";
  if (scienceTarget?.body === scienceData.body) scienceTarget = null;
  const imported = scienceData.imported_player
    ? t("scienceImportOwner", pname(scienceData.imported_player), scienceData.imported, fmt(scienceData.imported_points))
    : t("scienceImported", scienceData.imported);
  put($("science-status"), packet ? t("demoScience") : scienceData.catalog ? imported : t("sciencePartial", scienceData.imported));
  const rows = scienceData.rows.filter((row) =>
    (!biome.value || row.biome === biome.value) &&
    (!$("science-left").checked || row.earned == null || row.cap - row.earned > .005));
  rows.sort((a, b) => a.biome.localeCompare(b.biome) ||
    SCI_SITUATIONS.indexOf(a.situation) - SCI_SITUATIONS.indexOf(b.situation) ||
    a.title.localeCompare(b.title));
  setHTML($("science-results"), rows.length ? h`<ul class="science-rows">${rows.map((row) => {
    const status = row.earned == null ? t("scienceUntested")
      : row.cap - row.earned > .005 ? t("scienceRemaining", fmt(row.cap - row.earned))
      : t("scienceComplete");
    const location = SCI_LABELS[SCI_SITUATIONS.indexOf(row.situation)]?.[lang === "en" ? 1 : 0];
    return h`<li><div><b>${row.title}</b><small>${[row.biome || t("scienceNoBiome"), location].filter(Boolean).join(" · ")}</small>${row.imported_player ? h`<small>${pname(row.imported_player)} · ${t("scienceFromImport")}</small>` : ""}</div>
      <span class="science-result">${status}${row.earned != null ? h`<small>${fmt(row.earned)} / ${fmt(row.cap)}</small>` : ""}</span></li>`;
  })}</ul>` : h`<p class="subtle">${t("noMatch")}</p>`);
  setHTML($("science-scores"), h`${PLAYERS.map((pilot) => {
    const score = scienceData.totals.find((x) => x.player === pilot);
    return h`<span class="chip ${pilot}"><i></i>${pname(pilot)} · ${fmt(score?.points ?? 0)} ${t("sciencePoints")}</span>`;
  })}`);
  setHTML($("science-recent"), scienceData.recent.length ? h`<ul class="science-rows">${scienceData.recent.map((award) => h`<li>
    <div><b>${award.title}</b><small>${[pname(award.player), award.vessel, when(award.ts)].filter(Boolean).join(" · ")}</small></div>
    <b>+${fmt(award.points)}</b></li>`)}</ul>` : h`<p class="subtle">${t("scienceNoAwards")}</p>`);
}
async function loadScience() {
  if (atlasTab !== 'science') return;
  const req = ++scienceRequest;
  const body = scienceTarget?.body || $("science-body").value || "Kerbin";
  if (packet) {
    scienceData = packet.science?.[body] || null;
    drawScience();
    return;
  }
  try {
    const data = await get("/api/v1/science?body=" + encodeURIComponent(body));
    if (req !== scienceRequest) return;
    scienceData = data;
    drawScience();
  } catch {
    if (req === scienceRequest) put($("science-status"), t("scienceError"));
  }
}
let scanData = null, scanRequest = 0, scanTarget = null;
const SCAN_WIDTH = 360, SCAN_HEIGHT = 180, SCAN_LAYER_BYTES = SCAN_WIDTH * SCAN_HEIGHT / 8;
function drawScans() {
  if (!scanData) return;
  const bodies = [...new Set([scanData.body, ...scanData.bodies])];
  setHTML($("scan-body"), h`${bodies.map((body) => h`<option value="${body}">${body}</option>`)}`);
  $("scan-body").value = scanData.body;
  const layer = Number($("scan-layer").value) * SCAN_LAYER_BYTES;
  const masks = PLAYERS.map((id) => scanData.players[id] ? atob(scanData.players[id].mask) : "");
  const canvas = $("scan-map"), context = canvas.getContext("2d");
  if (!context) return;
  canvas.width = SCAN_WIDTH;
  canvas.height = SCAN_HEIGHT;
  const atlasAsset = window.Atlas;
  const body = atlasAsset?.catalog("stock").get(scanData.body);
  const texture = body && !body.unknown ? atlasAsset.textures.textureCanvas(atlasAsset.textures.texture(body.look.recipe, 256)) : null;
  if (texture) context.drawImage(texture, 0, 0, SCAN_WIDTH, SCAN_HEIGHT);
  const grid = context.getImageData(0, 0, SCAN_WIDTH, SCAN_HEIGHT);
  const counts = [0, 0, 0, 0];
  const colours = [[19, 34, 49], [99, 182, 255], [255, 190, 86], [216, 171, 255]];
  for (let y = 0; y < SCAN_HEIGHT; y++) {
    for (let x = 0; x < SCAN_WIDTH; x++) {
      const i = y * SCAN_WIDTH + x, bit = 1 << (i % 8), offset = layer + (i >> 3);
      const group = (masks[0].charCodeAt(offset) & bit ? 1 : 0) +
        (masks[1].charCodeAt(offset) & bit ? 2 : 0);
      counts[group]++;
      const pixel = ((SCAN_HEIGHT - 1 - y) * SCAN_WIDTH + x) * 4;
      const graticule = group === 0 && (x % 30 === 0 || y % 30 === 0) ? 18 : 0;
      const relief = texture ? grid.data[pixel] * (group ? .13 : .22) : 0;
      const colour = colours[group];
      grid.data[pixel] = colour[0] + graticule + relief;
      grid.data[pixel + 1] = colour[1] + graticule + relief;
      grid.data[pixel + 2] = colour[2] + graticule + relief;
      grid.data[pixel + 3] = 255;
    }
  }
  context.putImageData(grid, 0, 0);
  const pct = (n) => nf(n * 100 / (SCAN_WIDTH * SCAN_HEIGHT), 1) + "%";
  setHTML($("scan-legend"), h`
    <strong>${t("scanShared")} · ${pct(counts[1] + counts[2] + counts[3])}</strong>
    <span class="chip p1"><i></i>${pname("p1")} · ${pct(counts[1] + counts[3])}</span>
    <span class="chip p2"><i></i>${pname("p2")} · ${pct(counts[2] + counts[3])}</span>
    <span class="chip scan-overlap"><i></i>${t("scanBoth")} · ${pct(counts[3])}</span>`);
  put($("scan-status"), packet || nowData?.source === "demo" ? t("scanSample") :
    !scanData.bodies.length ? t("scanWaiting") : counts[0] === SCAN_WIDTH * SCAN_HEIGHT ? t("scanEmpty") : "");
}
async function loadScans() {
  if (atlasTab !== "scans") return;
  const req = ++scanRequest, body = scanTarget || $("scan-body").value || "Mun";
  try {
    const data = packet ? packet.scans?.body === body ? packet.scans : { body, bodies: packet.scans?.bodies || [], players: {} }
      : await get("/api/v1/scans?body=" + encodeURIComponent(body));
    if (req !== scanRequest || atlasTab !== "scans") return;
    scanData = data;
    scanTarget = null;
    drawScans();
  } catch {
    if (req === scanRequest) put($("scan-status"), t("scanError"));
  }
}
function selectAtlasTab(tab, load = true) {
  atlasTab = tab;
  $("science-panel").hidden = tab !== "science";
  $("scan-panel").hidden = tab !== "scans";
  $("tr").hidden = tab !== "map";
  for (const id of ["map", "science", "scans"]) $("atlas-" + id).setAttribute("aria-pressed", String(id === tab));
  if (!load) return;
  if (tab === "science") loadScience();
  else if (tab === "scans") {
    if (!scanData) put($("scan-status"), t("scanLoading"));
    loadScans();
  } else drawTracker();
}
for (const tab of ["map", "science", "scans"]) $("atlas-" + tab).onclick = () => selectAtlasTab(tab);
$("scan-body").onchange = () => { scanTarget = null; loadScans(); };
$("scan-layer").onchange = drawScans;
$("science-body").onchange = () => { scienceTarget = null; $("science-biome").value = ""; loadScience(); };
$("science-biome").onchange = drawScience;
$("science-left").onchange = drawScience;
function drawTracker() {
  $("atlas-tabs").hidden = Boolean(packet && !packet.science);
  if (atlasTab === "scans") return;
  if (atlasTab === "science") { drawScience(); return; }
  if (!nowData) return;
  drawContractPanel();
  const row = nowData.players[followed],
    s = row.sample || {},
    phase = phaseOf(row),
    mode = zoom || autoZoom(row);
  const active = (packet ? PLAYERS : liveContacts()).filter((id) => !trackingPilot || trackingPilot === id);
  const fleet = orbitalContacts().filter((object) => !trackingPilot || trackingPilot === object.player);
  setHTML($("tr-pilots"), h`${["", ...PLAYERS].map((id) => h`<button type="button" class="btn small ghost ${id}"
    data-act="tracking-pilot" data-p="${id}" data-fk="${"tracking-" + id}" aria-pressed="${String(trackingPilot === id)}">
    ${id ? pname(id) : t("trackingAll")}</button>`)}`);
  const live = active.map((id) => {
    const r = nowData.players[id], sm = r.sample || {}, st = stateOf(r);
    return h`<button type="button" class="obj ${id}${id === followed ? " sel" : ""}" data-act="follow" data-p="${id}" data-fk="${"f" + id}" aria-pressed="${String(id === followed)}"><span class="dot is-${st}"></span><b>${sm.vessel_name || pname(id)}</b><span class="num">${phaseOf(r) === "idle" ? "" : words(dist(sm.alt_m))}</span><small>${pname(id)} · ${sm.body || "—"} · ${phaseLabel(r, phaseOf(r))}</small></button>`;
  });
  setHTML($("tr-list"), h`
    ${live.length ? h`<h3 class="lbl sub">${t("trackingLive")}</h3>${live}` : ""}
    ${fleet.length ? h`<h3 class="lbl sub">${t("trackingOrbit")}</h3>${fleet.map((o) => h`<button type="button"
      class="obj ${o.player || ""}" data-act="tracking-orbit" data-key="${o.key}" data-fk="${o.key}">
      <span class="dot arch"></span><b>${o.name}</b><small>${o.body} · ${o.player ? t("trackingLastPilot") + " " + pname(o.player) : t("trackingUnassigned")}</small></button>`)}` : ""}
    ${!live.length && !fleet.length ? h`<p class="subtle">${t("trackingNone")}</p>` : ""}
    ${!packet && luna?.status !== "online" ? h`<p class="subtle">${t("trackingNoSnapshot")}</p>` : ""}`);
  // Crumbs and zoom
  const info = BODIES[s.body],
    chain = [];
  if (s.body) {
    let b = s.body;
    while (b) {
      chain.unshift(b);
      b = BODIES[b]?.[2];
    }
  }
  if (atlasReady()) drawAtlas();
  else {
    // The SVG map: browsers without the atlas modules or without a 2D canvas.
    setHTML($("tr-crumbs"), h`${chain.map((b, i) => h`${i ? " › " : ""}<span>${b}</span>`)}${mode !== "system" ? h` › <span>${t("z." + mode)}</span>` : ""}${s.vessel_name ? h` › <b>${s.vessel_name}</b>` : ""}`);
    setHTML(
      $("tr-zoom"),
      h`${["system", "orbit", "surface"].map((z) => h`<button type="button" data-act="zoom" data-z="${z}" data-fk="${"z" + z}" aria-pressed="${String(z === mode)}">${t("z." + z)}</button>`)}`,
    );
    fit($("tr-plot"), (W, H) => mapSVG(W, H, followed, mode, false));
    setHTML(
      $("tr-legend"),
      h`${tag("live", t("tagLive"))}${tag("stale", t("tagStale"))}${mode === "orbit" && info ? tag("", t("tagTrueScale")) : ""}${mode === "orbit" && mapNotes.approx ? tag("pred", t("tagApprox")) : ""}${mode === "surface" ? tag("", t("tagGrid")) : ""}${mode === "surface" ? tag("ghost", t("tagLastSeen")) : ""}${mode === "system" ? tag("schem", t("tagSchematic")) : ""}`,
    );
  }
  // Context
  if (!packet && !active.includes(followed)) {
    setHTML($("tr-ctx"), h`<p class="subtle">${t("trackingLive")} · ${active.length}</p>`);
    setHTML($("tr-strip"), h``);
    return;
  }
  const list = details(row, phase);
  setHTML(
    $("tr-ctx"),
    h`<button type="button" class="ctxhead ${followed}" data-act="sheet" aria-expanded="${$("tr").classList.contains("open")}"><span><b class="pc">${pname(followed)}</b> ${fresh(row)}</span><span class="phase ${followed}">${phaseLabel(row, phase)}</span></button>
    <h2 class="ctxship">${s.vessel_name || t("noVessel")}</h2>
    <div class="subtle">${[s.body, latlon(s)].filter(Boolean).join(" · ")}</div>
    <div class="kv2">${phase === "idle" ? "" : list.map((r) => reading(r))}</div>
    ${environmentPanel(row)}
    <h3 class="lbl">${t("resources")}</h3>${bars(row)}
    <dl class="facts2"><div><dt>${t("gameTime")}</dt><dd>${Number.isFinite(s.game_ut) ? kerbinDate(s.game_ut) : "—"}</dd></div><div><dt>${t("source")}</dt><dd>${s.source || "—"} · ${when(s.observed_at_utc)}</dd></div></dl>
    <div class="act"><button type="button" class="btn small" data-act="watch" data-p="${followed}" data-fk="cwatch">${icon("broadcast")} ${t("v.broadcast")}</button><button type="button" class="btn small ghost" data-act="vessel" data-p="${followed}" data-name="${s.vessel_name || ""}" data-fk="chist">${t("vesselHistory")}</button></div>`,
  );
  setHTML($("tr-strip"), h`${feed.slice(0, 6).map((e) => {
    known.set(e.id, e);
    return h`<button type="button" class="ev2 ${e.player_id}" data-act="replay" data-id="${e.id}" data-fk="${"s" + e.id}">${kindIcon(e.type)}<span class="mono">${clock(e.real_timestamp)}</span><b>${kindName(e.type)}</b> ${ship(e)}</button>`;
  })}`);
}

/* ---------- broadcast ---------- */
const ASCENT = ["pad", "ascent", "coast", "insertion", "orbit"],
  DESCENT = ["orbit", "landing", "touchdown", "surface"];
let operatorPilot = null;
try {
  const saved = localStorage.getItem("pato-operator-pilot");
  if (PLAYERS.includes(saved)) operatorPilot = saved;
} catch {}
// A kept pilot stays kept: looking at the other one is only a glance.
let glance = null, switchedAt = 0;
const broadcastPilot = () => glance || operatorPilot || followed;

function pinOperator(id) {
  operatorPilot = id;
  try {
    if (id) localStorage.setItem("pato-operator-pilot", id);
    else localStorage.removeItem("pato-operator-pilot");
  } catch {}
  if (id) clearLaunch();
}

$("bc-operator").onclick = () => {
  if (!nowData) return;
  const id = broadcastPilot(), release = operatorPilot === id;
  glance = null;
  pinOperator(release ? null : id);
  if (release) followed = id;
  drawView();
  loadFlightPlan(broadcastPilot());
};

function selectBroadcastPilot(id) {
  broadcastReview = null;
  if (operatorPilot) glance = id === operatorPilot ? null : id;
  else {
    followed = id;
    chosen = true;
    zoom = null;
  }
}
// Only confirmed, new Chronicle events can start a shot. The first page of
// history establishes the baseline, so opening the broadcast never replays it.
let launchBaseline = false, launchTimer = 0, launchQueue = [];
const seenLaunches = new Set();
const launchShot = $("bc-launch");

function clearLaunch() {
  clearTimeout(launchTimer);
  launchTimer = 0;
  launchQueue = [];
  if (document.activeElement === $("bc-launch-skip") && view === "broadcast" && !document.hidden)
    $(operatorPilot ? "bc-operator" : "auto").focus({ preventScroll: true });
  launchShot.hidden = true;
}

function nextLaunch() {
  const event = launchQueue.shift();
  if (!event || operatorPilot || view !== "broadcast" || document.hidden) {
    clearLaunch();
    return;
  }
  launchShot.hidden = true;
  void launchShot.offsetWidth; // Restart CSS keyframes for consecutive launches.
  launchShot.dataset.pilot = event.player_id;
  put($("bc-launch-ship"), ship(event));
  put($("bc-launch-pilot"), [pname(event.player_id), event.body].filter(Boolean).join(" · "));
  if ($("auto").checked) followed = event.player_id;
  launchShot.hidden = false;
  launchTimer = setTimeout(nextLaunch, 3600);
}

function detectLaunchShots(events) {
  const launch = events.filter((event) => event.type === "launch" && !event.reverted);
  if (launchBaseline && view === "broadcast" && !operatorPilot && !document.hidden) {
    const fresh = launch.filter((event) =>
      !seenLaunches.has(event.id) && (packet || Math.abs(Date.now() - Date.parse(event.real_timestamp)) <= 20000)
    );
    launchQueue.push(...fresh.reverse());
    if (!launchTimer && launchQueue.length) nextLaunch();
  }
  for (const event of launch) seenLaunches.add(event.id);
  launchBaseline = true;
}
$("bc-launch-skip").onclick = clearLaunch;
function broadcastChart(row, phase, mode) {
  if (mode === "speed") return { name: t("speed"), pick: (s) => s.speed_m_s, format: velo };
  if (mode === "alt") return { name: t("altitude"), pick: (s) => s.alt_m, area: true };
  if (mode === "vertical") return { name: t("reviewVertical"), pick: (s) => s.vspeed_m_s, format: velo };
  if (mode === "throttle") return { name: t("throttle"), pick: (s) => s.throttle == null ? null : s.throttle * 100, format: (v) => ({ value: nf(v), unit: "%" }) };
  if (mode === "heat") return { name: t("hotPart"), pick: (s) => s.hot_part_temp_k > 0 ? s.hot_part_temp_k - 273.15 : null, format: (v) => ({ value: nf(v), unit: "°C" }) };
  return chartSpec(row, phase);
}
let broadcastReview = null;
const flightPlans = new Map();
const pendingPlans = new Set();
const savedCourses = new Map();
$("bc-plan-jump").onclick = () => $("bc-flight-plan").scrollIntoView({ block: "start" });
async function loadFlightPlan(id) {
  if (packet || document.hidden || pendingPlans.has(id)) return;
  pendingPlans.add(id);
  try {
    const plan = await get("/api/v1/flight-plan?player=" + encodeURIComponent(id));
    flightPlans.set(id, plan);
    planReceivedAt.set(id, Date.now());
  } catch {
    flightPlans.delete(id);
  } finally {
    pendingPlans.delete(id);
    if (view === "broadcast" && broadcastPilot() === id && nowData) {
      const row = nowData.players[id], plan = activeBroadcastPlan(id, row);
      drawFlightPlan(id, row, plan);
      if (inFlight(row)) drawBroadcastGauges(row, phaseOf(row), plan);
    }
    if (view === "tracker" && atlasTab === "map" && contractLayer && contractPilot() === id)
      drawTracker();
  }
}

function flightPlanMap(W, H, lines, markers, label) {
  if (W < 140 || H < 120) return h``;
  const all = [...lines.flatMap((line) => line.points), ...markers.map((m) => m.point)],
    left = Math.min(...all.map((p) => p.x)), right = Math.max(...all.map((p) => p.x)),
    top = Math.max(...all.map((p) => p.y)), bottom = Math.min(...all.map((p) => p.y)),
    k = Math.min((W - 60) / Math.max(1000, right - left), (H - 48) / Math.max(1000, top - bottom)),
    X = (p) => W / 2 + (p.x - (left + right) / 2) * k,
    Y = (p) => H / 2 - (p.y - (top + bottom) / 2) * k,
    labels = labeller(W, H);
  const guides = [];
  for (let x = 20; x < W; x += 32) guides.push(h`<line class="grid" x1="${x}" y1="0" x2="${x}" y2="${H}"/>`);
  for (let y = 16; y < H; y += 32) guides.push(h`<line class="grid" x1="0" y1="${y}" x2="${W}" y2="${y}"/>`);
  const traces = lines.map((line) => h`<polyline class="plan-track ${line.color}"
    points="${line.points.map((p) => X(p).toFixed(1) + "," + Y(p).toFixed(1)).join(" ")}"/>`);
  const dots = markers.map((m) => {
    const x = X(m.point), y = Y(m.point);
    labels.reserve(x - 5, y - 5, x + 5, y + 5);
    labels.add(x + (x < W * 0.6 ? 9 : -9), y - 5, m.name, { anchor: x < W * 0.6 ? "start" : "end" });
    return h`<circle class="plan-dot ${m.color || ""}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${m.radius || 4}"/>`;
  });
  return h`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${label}">${guides}${traces}${dots}${labels.html()}</svg>`;
}

function demoFlightAssist(id, row) {
  // The portable scenario supplies fictional assistance figures alongside its telemetry.
  const s = row.sample;
  if (!s || !Number.isFinite(s.game_ut)) return null;
  const phase = phaseOf(row);
  const plan = { active: { name: s.vessel_name, body: s.body }, ut: s.game_ut, events: [] };
  if (id === "p2" && phase === "landing" && s.agl_m > 0) {
    return { ...plan, braking: { height_m: s.agl_m, descent_m_s: Math.max(1, -(s.vspeed_m_s ?? 0)),
      upward_thrust_kn: 30, mass_t: s.mass_t || 10, gravity_m_s2: 1.63, mode: "vacuum_full" } };
  }
  if (id === "p1" && ["orbit", "coast", "insertion", "ascent"].includes(phase)) {
    return { ...plan, demoCourse: { outcome: "miss", return_pe_m: 102000 },
      maneuver: { ut: s.game_ut + 180, delta_v_m_s: 18, outcome: "free_return", return_pe_m: 32000 } };
  }
  return null;
}

function brakingEstimate(plan, row) {
  const b = plan.braking, s = row.sample || {}, ut = s.game_ut;
  if (!b || phaseOf(row) !== "landing" || !Number.isFinite(ut) || Math.abs(ut - plan.ut) > 8) return null;
  // Height and descent come from the newest sample; the snapshot only lends thrust, mass and gravity.
  const height = Number.isFinite(s.agl_m) ? s.agl_m : b.height_m,
    descent = Number.isFinite(s.vspeed_m_s) ? Math.max(0, -s.vspeed_m_s) : b.descent_m_s;
  const net = b.upward_thrust_kn / b.mass_t - b.gravity_m_s2;
  if (net <= .001) return { mode: b.mode, margin: null };
  const distance = descent ** 2 / (2 * net);
  return { mode: b.mode, distance, margin: height - distance, seconds: descent / net };
}

function landingBraking(estimate) {
  if (!estimate) return "";
  const { mode, distance, margin, seconds } = estimate;
  return h`<section class="plan-section brake-assist"><h4>${t("brakeTitle")}</h4>
    ${margin === null ? h`<p class="plan-outcome mun_impact">${t("brakeInsufficient")}</p>` : h`
      <div class="plan-readings">
        ${reading({ label: t("brakeMargin"), ...dist(margin), warn: margin <= 0 })}
        ${reading({ label: t("brakeDistance"), ...dist(distance) })}
        ${reading({ label: t("brakeTime"), value: span(seconds) })}
      </div>`}
    <p class="subtle">${t(mode === "vacuum_full" ? "brakeVacuum" : "brakeCurrent")} ${t("brakeLimits")}</p>
  </section>`;
}

function courseSummary(plan) {
  const route = plan.route || plan.demoCourse;
  return { outcome: route?.outcome, return_pe_m: route?.return_pe_m, separation_m: plan.approach?.separation_m,
    relative_speed_m_s: plan.approach?.speed_m_s };
}

function courseComparison(plan, id, ut) {
  const live = courseSummary(plan);
  let before = savedCourses.get(id);
  const craft = (p) => p.active.id || p.active.name;
  if (before && (craft(before) !== craft(plan) || ut < before.ut)) {
    savedCourses.delete(id);
    before = null;
  }
  const pairKey = (p) => p.lander && p.orbiter && [p.lander.id, p.orbiter.id].sort().join("/");
  const previous = before ? courseSummary(before) : null;
  if (previous && pairKey(before) !== pairKey(plan)) {
    previous.separation_m = null;
    previous.relative_speed_m_s = null;
  }
  const node = plan.maneuver?.ut >= ut ? plan.maneuver : null;
  if (!before && !node && !live.outcome && !Number.isFinite(live.separation_m)) return "";
  const stats = [
    { field: "return_pe_m", label: t("planReturnPe"), format: dist },
    { field: "separation_m", label: t("planDistance"), format: dist },
    { field: "relative_speed_m_s", label: t("planRelativeSpeed"), format: velo },
  ];
  const card = (title, state, reference, note = "") => {
    const metrics = stats.filter(({field}) => Number.isFinite(state[field]));
    return h`<div class="plan-compare-card"><h5>${title}</h5>
      ${state.outcome ? h`<strong>${t("plan." + state.outcome)}</strong>` : ""}
      ${!state.outcome && !metrics.length ? h`<small>${t("planNoCourse")}</small>` : ""}
      ${metrics.map(({field, label, format}) => {
        const diff = state[field] - (reference?.[field] ?? NaN);
        return h`<div class="plan-compare-metric"><span>${label}</span><b>${words(format(state[field]))}</b>
          ${Number.isFinite(diff) && Math.abs(diff) >= 1 ? h`<small>${diff > 0 ? "+" : ""}${words(format(diff))}</small>` : ""}</div>`;
      })}
      ${note ? h`<small>${note}</small>` : ""}
    </div>`;
  };
  return h`<section class="plan-section"><div class="stagehead"><h4>${t("planCompare")}</h4>
    ${node || live.outcome || Number.isFinite(live.separation_m) ? h`<button type="button" class="btn small ghost" data-act="plan-save" data-fk="plan-save">${t("planSaveBefore")}</button>` : ""}
    ${before ? h`<button type="button" class="btn small ghost" data-act="plan-clear" data-fk="plan-clear">${t("planForgetBefore")}</button>` : ""}
    </div>
    ${previous ? h`<div class="plan-compare-grid">${card(t("planBefore"), previous, null)}${card(t("planNowCourse"), live, previous)}</div>` : ""}
    ${node ? h`<div class="plan-compare-grid">${card(t("planNowCourse"), live, null)}
      ${card(t("planAfterNode"), node, live, t("planNodeDv") + " " + words(velo(node.delta_v_m_s)) + " · " + t("planNodeNote"))}</div>` : ""}
  </section>`;
}

function drawTraceControls(rows, review, idle) {
  const slider = $("bc-cursor"), output = $("bc-review-readout");
  $("bc-review").hidden = !review && (idle || rows.length < 2);
  $("bc-review-live").hidden = !review;
  slider.max = Math.max(0, rows.length - 1);
  slider.value = review?.index ?? slider.max;
  if (!review) {
    slider.setAttribute("aria-valuetext", t("now"));
    put(output, "");
    return;
  }
  const sample = rows[review.index];
  const offset = (Date.parse(sample.observed_at_utc) - Date.parse(rows.at(-1).observed_at_utc)) / 1000;
  const stamp = t("reviewAgo", nf(Math.abs(offset), 1), review.vessel);
  slider.setAttribute("aria-valuetext", stamp);
  const values = [stamp];
  if (Number.isInteger(sample.stage)) values.push(t("stage") + " " + sample.stage);
  if (Number.isFinite(sample.throttle)) values.push(t("throttle") + " " + nf(sample.throttle * 100) + "%");
  if (Number.isFinite(sample.vspeed_m_s)) values.push(t("reviewVertical") + " " + words(velo(sample.vspeed_m_s)));
  if (sample.hot_part_temp_k > 0) {
    const limit = Number.isFinite(sample.hot_part_ratio) ? " (" + nf(sample.hot_part_ratio * 100) + " " + t("thermalLimit") + ")" : "";
    values.push(t("hotPart") + " " + nf(sample.hot_part_temp_k - 273.15) + " °C" + limit);
  }
  put(output, values.join(" · "));
  return offset;
}

$("bc-cursor").oninput = (event) => {
  const pilot = broadcastPilot(), row = nowData?.players[pilot];
  if (!row) return;
  if (!broadcastReview) {
    const rows = row.trace || [];
    if (!rows.length) return;
    broadcastReview = { pilot, vessel: ship(row.sample), row, phase: phaseOf(row), rows: rows.slice() };
  }
  broadcastReview.index = Math.min(Number(event.target.value), broadcastReview.rows.length - 1);
  drawBroadcast();
};
$("bc-review-live").onclick = () => {
  broadcastReview = null;
  drawBroadcast();
};

function activeBroadcastPlan(id, row) {
  if (stateOf(row) !== "online") return null;
  const candidate = packet ? demoFlightAssist(id, row) : flightPlans.get(id);
  if (!candidate) return null;
  const sample = row.sample || {}, sampleId = sample.vessel_id?.replaceAll("-", "");
  const same = /^[0-9a-f]{32}$/i.test(sampleId)
    ? candidate.active.id?.replaceAll("-", "") === sampleId.toLowerCase()
    : candidate.active.name === sample.vessel_name && candidate.active.body === sample.body;
  return same ? candidate : null;
}

function drawFlightPlan(id, row, plan) {
  const panel = $("bc-flight-plan"),
    jump = $("bc-plan-jump"),
    sample = row.sample || {},
    route = plan?.route,
    approach = plan?.approach,
    pairTracks = approach || plan?.pair_tracks,
    previousMaps = panel.querySelectorAll(".plan-map");
  // The plan is a few seconds old and the game may be warping: count down from the newest game time known.
  const nowUt = plan && (Number.isFinite(sample.game_ut) ? Math.max(plan.ut, sample.game_ut) : plan.ut),
    braking = plan && brakingEstimate(plan, row),
    comparison = plan ? courseComparison(plan, id, nowUt) : "",
    pair = plan && (plan.lander || plan.orbiter);
  // The panel shows only when at least one of its sections has something to say.
  if (!plan || (!braking && !comparison && !route && !pair && !plan.events.length)) {
    for (const map of previousMaps) unfit(map);
    setHTML(panel, h``);
    panel.hidden = true;
    jump.hidden = true;
    return;
  }
  panel.hidden = false;
  jump.hidden = false;
  const impact = route?.outcome === "mun_impact" ? route.tracks.find((track) => track.end === "SURFACE") : null;
  const brakeLabel = braking && (braking.margin === null ? t("brakeTitle")
    : t("brakeTitle") + " · " + (braking.margin > 0 ? "+" : "") + words(dist(braking.margin)));
  put(jump, brakeLabel || (route ? t("plan." + route.outcome)
    : approach ? t("planClosest") + " · " + span(Math.max(0, approach.ut - nowUt)) : t("planTitle")));
  const time = (ut) => span(Math.max(0, ut - nowUt)),
    clockReading = (label, ut) => ({ label: t(label), value: time(ut), sub: kerbinDate(ut) }),
    vessel = (v, label, cls) => v && h`<div class="plan-craft ${cls}"><span class="lbl">${t(label)}</span>
      <strong>${v.name}</strong><small>${[v.body, sitName(v.situation), words(dist(v.altitude_m))].join(" · ")}</small></div>`;
  for (const map of previousMaps) unfit(map);
  setHTML(panel, h`
    <h3 class="lbl">${t("planTitle")}</h3>
    ${landingBraking(braking)}
    ${comparison}
    ${route ? h`<section class="plan-section"><h4>Kerbin → Mun → Kerbin</h4>
      <p class="plan-outcome ${route.outcome}">${t("plan." + route.outcome)}</p>
      <div id="plan-route-map" class="plan-map"></div>
      <div class="plan-readings">
        ${route.has_flyby ? reading(clockReading("planFlyby", route.flyby_ut)) : ""}
        ${route.has_flyby ? reading({ label: t("planAltitude"), ...dist(route.flyby_alt_m) }) : ""}
        ${impact ? reading(clockReading("planImpact", impact.end_ut)) : ""}
        ${route.has_entry ? reading(clockReading("planEntry", route.entry_ut)) : ""}
        ${["free_return", "miss"].includes(route.outcome) && Number.isFinite(route.return_pe_m) ? reading({ label: t("planReturnPe"), ...dist(route.return_pe_m) }) : ""}
      </div></section>` : ""}
    ${pair ? h`<section class="plan-section"><h4>${t("planRendezvous")}</h4>
      <div class="plan-pair">${vessel(plan.lander, "planLander", "lander")}${vessel(plan.orbiter, "planOrbiter", "orbiter")}</div>
      ${pairTracks?.first?.length || pairTracks?.second?.length ? h`<div id="plan-approach-map" class="plan-map"></div>` : ""}
      ${approach ? h`<div class="plan-readings">
        ${reading(clockReading("planClosest", approach.ut))}
        ${reading({ label: t("planDistance"), ...dist(approach.separation_m) })}
        ${reading({ label: t("planRelativeSpeed"), ...velo(approach.speed_m_s) })}
        ${reading(clockReading("planWindow", approach.horizon_ut))}
      </div>` : h`<p class="bc-context">${t("planNoApproach")}</p>`}</section>` : ""}
    ${route || approach ? h`<p class="bc-context">${t("planCoast")}</p>` : ""}
    ${plan.events.length ? h`<ol class="flightlog">${plan.events.slice().reverse().map((event) => h`<li>
      <time class="mono">${kerbinDate(event.ut)}</time><span><b>${t("plan." + event.kind)}</b> · ${event.first} / ${event.second}</span>
    </li>`)}</ol>` : ""}
  `);
  const origin = { x: 0, y: 0 };
  if (route) {
    const lines = route.tracks.map((track, i) => ({ points: track.points, color: track.body === "Mun" ? "lander" : i ? "orbiter" : "outbound" })),
      last = route.tracks.at(-1),
      markers = [{ point: origin, name: "Kerbin", radius: 7 }, { point: lines[0].points[0], name: t("planNow") }];
    if (route.has_flyby) markers.push({ point: route.mun_point, name: "Mun", radius: 6 }, { point: route.flyby_point, name: t("planFlyby"), color: "lander" });
    if (impact) markers.push({ point: impact.points.at(-1), name: t("planImpact"), color: "lander", radius: 6 });
    if (route.has_entry) markers.push({ point: last.points.at(-1), name: t("planEntry"), color: "orbiter" });
    if (route.history.length > 1) lines.unshift({ points: [...route.history, lines[0].points[0]], color: "observed" });
    fit($("plan-route-map"), (W, H) => flightPlanMap(W, H, lines, markers, t("planTitle")));
  }
  if ($("plan-approach-map")) {
    const lines = [{ points: pairTracks.first, color: "lander", craft: plan.lander },
      { points: pairTracks.second, color: "orbiter", craft: plan.orbiter }].filter((line) => line.points?.length && line.craft),
      markers = [{ point: origin, name: (plan.lander || plan.orbiter).body, radius: 7 },
        ...lines.map((l) => ({ point: l.points[0], name: l.craft.name, color: l.color }))];
    if (approach?.closest_first && approach.closest_second) {
      lines.push({ points: [approach.closest_first, approach.closest_second], color: "closest" });
      markers.push({ point: approach.closest_first, name: t("planClosest"), color: "lander" },
        { point: approach.closest_second, name: "", color: "orbiter" });
    }
    fit($("plan-approach-map"), (W, H) => flightPlanMap(W, H, lines, markers, t("planRendezvous")));
  }
}

$("bc-chart-mode").onchange = drawBroadcast;
$("bc-map-mode").onchange = drawBroadcast;

function drawBroadcastGauges(row, phase, plan) {
  let readings = gaugesFor(row, phase);
  const approach = plan?.approach,
    nowUt = Math.max(plan?.ut ?? NaN, row.sample?.game_ut ?? NaN);
  if (phase === "orbit" && approach?.ut >= nowUt) {
    readings = [
      readings[0],
      { label: t("planClosest"), value: span(approach.ut - nowUt) },
      { label: t("planDistance"), ...dist(approach.separation_m) },
      { label: t("planRelativeSpeed"), ...velo(approach.speed_m_s) },
    ];
  }
  // The braking estimate matters more than the total speed on the way down.
  const estimate = phase === "landing" && plan && brakingEstimate(plan, row);
  if (estimate) {
    readings[2] = estimate.margin === null
      ? { label: t("brakeTitle"), value: t("operatorNoBrake"), warn: true }
      : { label: t("brakeMargin"), ...dist(estimate.margin), warn: estimate.margin <= 0 };
  }
  setHTML($("bc-gauges"), h`${readings.map((r, i) => reading(r, { accent: i === 0 }))}`);
}
function watchText(row, phase) {
  const body = row.sample?.body, contact = row.flight?.touchdown?.speed_m_s;
  if (phase === "touchdown") return t("w.touchdown", Number.isFinite(contact) ? words(velo(contact)) : "");
  return L["w." + phase] ? t("w." + phase, body, BODIES[body]?.[1]) : "";
}
// Launcher, game, flight: how far the signal gets. Silence says nothing about the first two.
function signalWay(link) {
  const waiting = link === "waiting";
  const step = (name, state, cls) => h`<li class="${cls}"><b>${t(name)}</b><small>${t(state)}</small></li>`;
  return h`${step("wayLauncher", waiting ? "waySends" : "waySilent", waiting ? "ok" : "")}${step("wayGame", waiting ? "wayAnswers" : "waySilent", waiting ? "ok far" : "")}${step("wayFlight", "wayNoData", waiting ? "wait" : "")}`;
}
function otherPilot(id) {
  const row = nowData.players[id], phase = phaseOf(row), fly = inFlight(row), link = linkOf(row), last = latestOf(id),
    first = fly && hero(row, phase)[0];
  return h`<button type="button" class="other ${id}" data-act="broadcast-follow" data-p="${id}" data-fk="bc-other">
    <span class="name"><b class="pc">${pname(id)}</b> ${signal(row)}</span>
    <b class="other-ship">${fly || link === "lost" ? ship(row.sample) : link === "waiting" ? t("waitingFlight") : last ? ship(last.e) : noFlightTitle()}</b>
    <span class="other-now">${fly ? h`${phaseLabel(row, phase)}${first && first.value !== "—" ? h`, ${first.label.toLowerCase()} <b class="num">${words(first)}</b>` : ""}` : last ? last.text : ""}</span>
    <span class="other-go">${fly ? t("watchFlight", id) : t("showPilot", id)}</span></button>`;
}
function drawIdle(id, row, link) {
  const other = PLAYERS.find((p) => p !== id), orow = nowData.players[other], flies = orow && inFlight(orow),
    nobody = !flies && link === "off" && linkOf(orow) === "off", last = latestOf(id);
  $("bc-invite").hidden = !flies;
  $("bc-invite").className = "bc-panel bc-invite " + other;
  if (flies) {
    const phase = phaseOf(orow);
    setHTML($("bc-invite"), h`<div><div class="name"><b class="pc">${pname(other)}</b> ${signal(orow)}</div><h3>${ship(orow.sample)}</h3>
      <div class="vs"><span class="phase">${phaseLabel(orow, phase)}</span> ${orow.sample.body || ""}</div>
      <div class="kv">${hero(orow, phase).slice(0, 2).map((r) => reading({ ...r, sub: "" }))}</div></div>
      <button type="button" class="btn op-watch" data-act="broadcast-follow" data-p="${other}" data-fk="bc-invite">${t("watchFlight", other)}</button>`);
  }
  put($("bc-title"), link === "unknown" ? t("sigUnknown") : link === "waiting" ? t("waitingFlightOf", id) : link === "lost" ? t("lostTitle", ship(row.sample)) : nobody ? t("nobodyTitle") : t("offTitle", pname(id)));
  const seen = PLAYERS.map((p) => [p, age(nowData.players[p])]).filter(([, a]) => a != null).map(([p, a]) => pname(p) + " " + atTime(realNow() - a * 1000)).join(", ");
  put($("bc-watch"), link === "unknown" ? t("cutText") : link === "waiting" ? t("waitingText") : link === "lost" ? t("lostText", span(age(row)), lastReading(row)) : nobody ? t("nobodyText", seen) : t("offText"));
  $("bc-way").hidden = nobody || link === "unknown";
  setHTML($("bc-way"), signalWay(link));
  $("bc-last").hidden = !last;
  $("bc-last").className = "bc-panel bc-last " + id;
  if (last) setHTML($("bc-last"), h`${last.e.type === "crash" ? h`<div class="mom-pic mark-crash">${kindIcon("crash")}</div>` : last.e.type === "landing" && last.e.body === "Kerbin" ? h`<div class="mom-pic mark-badge">${icon("history")}</div>` : crop(last.e.type, "")}
    <div><span class="lbl">${t("lastEventOf", id)}</span><h3>${ship(last.e)}</h3><p>${last.text}</p></div>
    <div class="act"><button type="button" class="btn ghost" data-act="replay" data-id="${last.e.id}" data-fk="bc-replay" aria-label="${t("replayOf", ship(last.e))}">${t("replay")}</button>${
      nobody ? h`<button type="button" class="btn op-watch" data-go="overview" data-fk="bc-evening">${t("seeEvening")}</button>` : ""}</div>`);
}

function drawBroadcast() {
  if (!nowData) return;
  const id = broadcastPilot(),
    row = nowData.players[id],
    s = row.sample || {},
    f = row.flight || {},
    phase = phaseOf(row),
    link = linkOf(row),
    idle = !inFlight(row),
    kept = operatorPilot === id;
  if (broadcastReview && broadcastReview.pilot !== id) broadcastReview = null;
  const review = broadcastReview;
  const plan = activeBroadcastPlan(id, row);
  drawFlightPlan(id, row, plan);
  $("bc").className = "bc " + id + " is-" + link + (idle ? " idle" : "");
  $("bc-back").hidden = !glance;
  if (glance) {
    $("bc-back").className = "bc-back " + operatorPilot;
    setHTML($("bc-back"), h`<span>${t("keptNote", operatorPilot)}</span><button type="button" class="btn ghost" data-act="broadcast-follow" data-p="${operatorPilot}" data-fk="bc-back">${t("backTo", operatorPilot)}</button>`);
  }
  put($("bc-name"), pname(id));
  setHTML($("bc-fresh"), signal(row));
  $("bc-operator").setAttribute("aria-pressed", String(kept));
  put($("bc-operator-text"), t(kept ? "releasePilot" : "keepPilot", id));
  $("bc-operator").setAttribute("aria-label", $("bc-operator-text").textContent);
  $("bc-auto").hidden = Boolean(operatorPilot);
  setHTML($("bc-who"), h`${PLAYERS.filter((p) => p !== id).map((p) => (idle && inFlight(nowData.players[p]) ? "" : otherPilot(p)))}`);
  for (const [part, shown] of [["bc-now", !idle], ["bc-gauges", !idle], ["bc-stage", !idle || review], ["bc-map-panel", !idle], ["bc-instruments", !idle], ["bc-log-panel", !idle], ["bc-next", idle]]) $(part).hidden = !shown;
  // A launch is announced even while the chart is away.
  const shot = $(idle && !review ? "bc-main" : "bc-stage");
  if (launchShot.parentElement !== shot) shot.append(launchShot);
  drawMissionCard();
  if (idle) drawIdle(id, row, link);
  else {
    for (const part of ["bc-invite", "bc-last", "bc-way"]) $(part).hidden = true;
    put($("bc-title"), ship(s));
    put($("bc-phase"), phaseLabel(row, phase));
    put($("bc-context"), s.body || "");
    put($("bc-met"), met(s.met_s));
    put($("bc-watch"), link === "cut" ? t("cutText") : link === "stale" ? t("staleText", fmt(age(row), "s")) : watchText(row, phase));
    drawBroadcastGauges(row, phase, plan);
  }
  const rows = review?.rows || row.trace || [];
  const cursor = drawTraceControls(rows, review, idle);
  if (!idle || review) {
    const spec = broadcastChart(review?.row || row, review?.phase || phase, $("bc-chart-mode").value);
    const trace = chartTrace(rows, spec, cursor);
    put($("bc-chart-name"), link === "stale" || link === "cut" ? t("chartBefore", spec.name) : t("chartWindow", spec.name, trace.seconds));
    fit($("bc-chart"), (W, H) => chartSVG(W, H, trace, spec, id, true, cursor));
  }
  if (idle) return;
  const notesCodes = (f.notes || []).map((n) => n.code);
  const chain = ["landing", "touchdown", "surface"].includes(phase) || (phase === "orbit" && notesCodes.includes("deorbit")) ? DESCENT : ASCENT;
  const at = chain.indexOf(phase);
  setHTML($("bc-steps"), h`${chain.map((p, i) => h`<span class="${i < at ? "done" : i === at ? "cur" : ""}">${t("p." + p)}</span>`)}`);
  const pickedMap = $("bc-map-mode").value,
    automaticMap = !s.body ? "system" : ["coast", "insertion", "orbit"].includes(phase) ? "orbit" : "surface",
    mapMode = pickedMap === "phase" ? automaticMap : pickedMap;
  put($("bc-map-title"), t(link === "live" ? "flightMap" : "lastPosition"));
  fit($("bc-map"), (W, H) => mapSVG(W, H, id, mapMode, true, true));
  put($("bc-map-note"), mapMode === "orbit" && s.body ? [s.body, t("bcSchematic")].join(" · ") : mapMode === "surface" && s.body ? [s.body, latlon(s)].filter(Boolean).join(" · ") : t("bcSystem"));
  // Mission log: what happened in this flight, timed against the mission clock.
  const notes = (f.notes || []).filter((n) => L["c." + n.code]).slice(-7).reverse();
  setHTML(
    $("bc-log"),
    notes.length
      ? h`${notes.map((n) => h`<li><time class="mono">${met(s.met_s - (s.game_ut - n.game_ut))}</time><b>${t("c." + n.code, n)}</b></li>`)}`
      : h`<li class="quiet">${t("noNotes")}</li>`,
  );
  const p = parts(row),
    toPe = { label: t("toPe"), value: s.pe_m > 0 && s.time_to_pe_s >= 0 ? span(s.time_to_pe_s) : "—" },
    mass = { label: t("mass"), value: Number.isFinite(s.mass_t) ? nf(s.mass_t, 1) : "—", unit: "t" },
    readings = (items) => h`<div class="bc-readings">${items.map((r) => reading(r))}</div>`;
  setHTML($("bc-instruments"), h`
    <section class="bc-panel"><h3 class="lbl">${t("bcMotion")}</h3>
      ${readings([p.alt, p.ground.label !== p.alt.label ? p.ground : null, p.speed, p.climb])}
    </section>
    <section class="bc-panel"><h3 class="lbl">${t("bcOrbit")}</h3>
      ${readings([p.ap, p.pe, p.toAp, toPe, Number.isFinite(s.orbit_speed_m_s) ? p.orbital : null])}
    </section>
    <section class="bc-panel"><h3 class="lbl">${t("bcVehicle")}</h3>
      ${readings([p.stage && { ...p.stage, sub: "" }, mass])}${bars(row)}
    </section>
    ${environment(row).length ? h`<section class="bc-panel bc-environment">${environmentPanel(row)}</section>` : ""}`);
}

/* ---------- missions ---------- */
const DEFAULT_MISSION = "mun-landing", SOLO_MISSION = "kerbin-orbit";
const MISSION_LABELS = {
  "kerbin-orbit": ["kerbinMission", "kerbinMissionRule"],
  "minmus-expedition": ["minmusMission", "minmusMissionRule"],
  [DEFAULT_MISSION]: ["munMission", "munMissionRule"],
};
let duoChoice = null, soloPilot = null, demoSoloPilot = null;
let missionRequest = 0, missionBusy = false, missionNotice = "", missionRetry = null;
const munSteps = () => PLAYERS.map((player) => ({ player, type: "landing", body: "Mun" }));
const missionSteps = (m) => m.steps || munSteps().map((step) => ({ ...step, event: m.landings?.[step.player] }));
function missionTitle(kind = DEFAULT_MISSION) {
  const labels = MISSION_LABELS[kind];
  return labels ? t(labels[0]) : kind;
}
const missionOptions = () => mission?.catalog || [{ kind: DEFAULT_MISSION, can_start: Boolean(mission?.can_start), steps: munSteps() }];
const missionPilot = (goal) => soloPilot
  || (mission?.mission?.kind === SOLO_MISSION && missionSteps(mission.mission)[0]?.player) || goal.steps[0]?.player;
const missionStepTitle = (step) => kindName(step.type) + " · " + step.body;

function missionDemo() {
  const sample = packet.missions || {
    catalog: [
      { kind: "kerbin-orbit", steps: [{ player: PLAYERS[0], type: "orbit", body: "Kerbin" }] },
      { kind: "minmus-expedition", steps: [{ player: PLAYERS[0], type: "orbit", body: "Minmus" }, { player: PLAYERS[1], type: "landing", body: "Minmus" }] },
      { kind: DEFAULT_MISSION, steps: munSteps() },
    ],
    opportunities: {
      science: { body: "Mun", biome: "Midlands", title: "Temperature Scan", situation: "SrfLanded" },
      scans: { body: "Mun", layer: 0, coverage: null },
    },
  };
  const catalog = sample.catalog.map((goal) => ({ ...goal, can_start: true }));
  const chosen = catalog.find((goal) => goal.kind === demoMission);
  const steps = chosen?.steps.map((step) => ({
    ...step,
    player: chosen.kind === SOLO_MISSION ? demoSoloPilot || step.player : step.player,
  })).map((step) => ({
    ...step,
    event: archive?.events.find((e) => e.player_id === step.player && e.type === step.type
      && e.body === step.body && !e.reverted) || null,
  }));
  return {
    ...sample, can_start: true, catalog,
    mission: chosen ? { kind: chosen.kind, steps, complete: steps.every((step) => step.event), can_abandon: true } : null,
  };
}
function missionEvidence(event, prefix) {
  if (!event?.id) return "";
  known.set(event.id, event);
  // A step the papers covered links to that edition, as the chronicle does.
  const printed = !event.reverted && archive?.articles?.some((a) => a.event_id === event.id);
  return h`<span class="mission-evidence"><small>${[ship(event), event.real_timestamp && when(event.real_timestamp)].filter(Boolean).join(" · ")}</small>${replayBtn(event)}${
    printed ? h`<button type="button" class="btn small ghost" data-act="press" data-id="${event.id}" data-fk="${prefix + event.id}">${icon("news")} ${t("pressSays")}</button>` : ""
  }</span>`;
}
// A flight that would fit this step but happened before the mission started: shown
// so the Chronicle and the count do not seem to disagree, and marked as not counted.
function missionEarlier(step, started) {
  if (!Number.isFinite(started)) return "";
  const e = feed.find((x) => x.player_id === step.player && x.type === step.type && x.body === step.body
    && Date.parse(x.real_timestamp) < started * 1000);
  if (!e) return "";
  return h`<small class="mission-earlier">${t("missionEarlier", [ship(e), e.real_timestamp && when(e.real_timestamp)].filter(Boolean).join(" · "))}</small>`;
}
function drawMissionSuggestions(opportunities) {
  const { science, scans } = opportunities;
  const layer = scans && ["scanBiome", "scanTerrain", "scanVisual"][scans.layer];
  const scanDetails = scans && [layer && t(layer), scans.coverage == null
    ? t("missionFirstScan") : t("missionCoverage", nf(scans.coverage, 1) + "%")].filter(Boolean).join(" · ");
  setHTML($("mission-suggestions"), h`
    ${!science && !scans ? h`<p class="subtle">${t("missionTodayNoIdeas")}</p>` : ""}
    <ul class="mission-suggestions">
      <li><div><b>${science?.title || t("scienceTab")}</b>
        ${science ? h`<small>${[science.body, science.biome, SCI_LABELS[SCI_SITUATIONS.indexOf(science.situation)]?.[lang === "en" ? 1 : 0]].filter(Boolean).join(" · ")}</small>` : ""}</div>
        <button type="button" class="btn small ghost" data-act="mission-atlas" data-tab="science" data-fk="today-science"
          data-body="${science?.body || "Kerbin"}" data-biome="${science?.biome || ""}">${t("missionScience")}</button></li>
      <li><div><b>${scans ? scans.body + " · " + t("scanTab") : t("scanTab")}</b>
        ${scanDetails ? h`<small>${scanDetails}</small>` : ""}</div>
        <button type="button" class="btn small ghost" data-act="mission-atlas" data-tab="scans" data-fk="today-scans"
          data-body="${scans?.body || "Mun"}" data-layer="${scans?.layer ?? 0}">${t("missionScans")}</button></li>
    </ul>`);
}

﻿
function missionCard(goal, mode, current) {
  const solo = mode === "solo";
  const active = current && (current.kind || DEFAULT_MISSION) === goal.kind
    && (!solo || missionSteps(current)[0]?.player === missionPilot(goal));
  const locked = Boolean(current && !current.complete);
  const own = !solo || packet || missionPilot(goal) === goal.steps[0]?.player;
  const steps = active ? missionSteps(current)
    : solo ? goal.steps.map((step) => ({ ...step, player: missionPilot(goal) })) : goal.steps;
  const done = steps.filter((step) => step.event).length;
  const title = missionTitle(goal.kind);
  const label = MISSION_LABELS[goal.kind];
  const body = steps[0]?.body || "Kerbin";
  const status = active ? (packet ? t("mSample") : t(current.complete ? "mComplete" : "mInProgress"))
    : t(goal.stock_required ? "mUnavailable" : "missionConfirmed");
  const hint = active && current.campaign_state === "waiting" ? t("missionWaitingCampaign")
    : active && current.campaign_state === "legacy" ? t("missionLegacy")
    : locked && !active ? t("missionAnotherActive", missionTitle(current.kind || DEFAULT_MISSION))
    : !own ? t("missionOtherPilot")
    : goal.stock_required ? t("missionStockRequired")
    : !locked && !goal.can_start ? t("missionHostHint")
    : active && current.complete ? ""
    : !active ? t("missionStartHint") : "";
  return h`<article class="mission-feature panel" id="mission-${mode}" tabindex="-1" aria-labelledby="mission-${mode}-title">
    <div class="mission-kind">
      <span class="lbl">${t(solo ? "missionSolo" : "missionTogether")}</span>
      ${solo ? h`<div class="mission-switch" role="group" aria-label="${t("missionSoloPilot")}">
        ${PLAYERS.map((pilot) => h`<button type="button" class="btn small ghost ${pilot}"
          data-act="mission-pilot" data-p="${pilot}" data-fk="mission-pilot-${pilot}"
          aria-pressed="${String(pilot === missionPilot(goal))}">${pname(pilot)}</button>`)}
      </div>` : ""}
      <span class="mission-tag" data-state="${active && !packet ? current.complete ? "complete" : "active" : "preview"}">${status}</span>
    </div>
    <h3 id="mission-${mode}-title">${title}</h3>
    ${label ? h`<p class="mission-rule">${t(label[1])}</p>` : ""}
    <div class="mission-feature-progress"><span>${t("missionStages")}</span><b class="num">${done} / ${steps.length}</b></div>
    <ul class="mission-steps">
      ${steps.map((step) => h`<li class="mission-pilot ${step.player}" data-landed="${String(Boolean(step.event))}">
        <span class="mission-tick" aria-hidden="true">${step.event ? "✓" : step.reverted ? "↶" : "○"}</span>
        <div>
          <b class="pc">${pname(step.player)}</b>
          <strong>${missionStepTitle(step)}</strong>
          <small>${t(step.event ? "missionCompleteStep" : step.reverted ? "missionRevertedStep" : active ? "missionWaitingStep" : "missionNoStart")}</small>
          ${missionEvidence(step.event, "mission-" + mode)}
          ${step.event || !active ? "" : missionEarlier(step, current.started)}
        </div>
      </li>`)}
    </ul>
    <div class="mission-foot">
      ${hint ? h`<p class="subtle">${hint}</p>` : ""}
      <div class="mission-actions">
        ${!locked && own && goal.can_start ? h`<button type="button" class="btn mission-start"
          data-act="mission-start" data-kind="${goal.kind}" data-fk="mission-start-${mode}" ${missionBusy ? new Raw("disabled") : ""}>
          ${t(missionBusy ? "missionWorking" : packet ? "mShowSample" : active ? "mStartAgain" : "mStart")}</button>` : ""}
        ${active && locked && current.can_abandon ? h`<button type="button" class="btn ghost"
          data-act="mission-abandon" data-fk="mission-abandon" ${missionBusy ? new Raw("disabled") : ""}>${t("missionAbandon")}</button>` : ""}
        <button type="button" class="btn ghost" data-act="mission-atlas" data-tab="map"
          data-body="${body}" data-fk="mission-map-${mode}">${t("missionAtlas")}</button>
      </div>
    </div>
  </article>`;
}

function drawMissions() {
  if (!mission) return;
  showMissionNotice(missionNotice);
  const current = mission.mission, kind = current && (current.kind || DEFAULT_MISSION);
  const catalog = missionOptions();
  const soloGoal = catalog.find((goal) => goal.kind === SOLO_MISSION);
  const duoGoal = catalog.find((goal) => goal.kind === (duoChoice || (kind && kind !== SOLO_MISSION ? kind : DEFAULT_MISSION)))
    || catalog.find((goal) => goal.kind !== SOLO_MISSION);
  setHTML($("mission-cards"), h`
    ${soloGoal ? missionCard(soloGoal, "solo", current) : ""}
    ${duoGoal ? missionCard(duoGoal, "duo", current) : ""}`);
  $("mission-picker").hidden = !catalog.length;
  setHTML($("mission-goals"), h`${catalog.map((goal) => h`
    <button type="button" class="mission-goal" data-act="mission-pick" data-kind="${goal.kind}"
      aria-controls="mission-${goal.kind === SOLO_MISSION ? "solo" : "duo"}" data-fk="mission-kind-${goal.kind}">
      <strong>${missionTitle(goal.kind)}</strong>
      <small>${t(goal.kind === SOLO_MISSION ? "missionSolo" : "missionTogether")}</small>
    </button>`)}`);
  $("mission-ideas").hidden = false;
  drawMissionSuggestions(mission.opportunities || {});
  const recent = mission.recent || [];
  $("mission-recent-panel").hidden = !recent.length;
  setHTML($("mission-recent"), h`<ul class="mission-recent">${recent.map((entry) => h`<li>
    <b>${missionTitle(entry.kind)}</b>
    ${missionSteps(entry).map((step) => step.event ? h`<div><small>${pname(step.player)} · ${missionStepTitle(step)}</small>${missionEvidence(step.event, "mission-past")}</div>` : "")}
  </li>`)}</ul>`);
}

function showMissionNotice(key) {
  put($("mission-status"), key ? t(key) : "");
  $("mission-refresh").hidden = !key || key === "missionWorking";
}

async function loadMission() {
  if (missionBusy) return;
  const request = ++missionRequest;
  try {
    const state = packet ? missionDemo() : await get("/api/v1/mission", { signal: AbortSignal.timeout(10000) });
    if (request !== missionRequest) return;
    if (state.mission?.id !== mission?.mission?.id) {
      duoChoice = null;
      soloPilot = null;
      if (state.mission?.kind === missionRetry?.kind) missionRetry = null;
    }
    mission = state;
    missionNotice = "";
  } catch {
    if (request === missionRequest) showMissionNotice(missionNotice || "mUnavailable");
    return;
  }
  drawMissions();
  if (view === "overview" || view === "broadcast") drawMissionCard();
}
async function mutateMission(kind) {
  if (missionBusy) return;
  const abandon = !kind;
  if (abandon && !window.confirm(t("missionAbandonConfirm"))) return;
  if (packet) {
    if (kind === SOLO_MISSION) demoSoloPilot = missionPilot(missionOptions().find((goal) => goal.kind === kind));
    demoMission = kind;
    return loadMission();
  }
  ++missionRequest;
  const request = abandon ? { id: mission.mission.id }
    : missionRetry?.kind === kind ? missionRetry : { kind, request_id: window.crypto?.randomUUID?.() };
  missionNotice = "missionWorking";
  try {
    missionBusy = true;
    drawMissions();
    const response = await fetch("/api/v1/mission" + (abandon ? "/abandon" : ""), {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Pato-Intent": "mission" },
      body: JSON.stringify(request),
      signal: AbortSignal.timeout(10000),
    });
    if (response.ok) {
      mission = await response.json();
      missionRetry = null;
      missionNotice = "";
    } else {
      missionRetry = null;
      missionNotice = abandon ? "missionAbandonFailed" : "mFailed";
    }
  } catch {
    if (!abandon) missionRetry = request;
    missionNotice = "missionUnknown";
  } finally {
    missionBusy = false;
    drawMissions();
  }
}

/* ---------- chronicle ---------- */
const tint = (id) => getComputedStyle(document.documentElement).getPropertyValue("--" + id).trim() || "#f6eedb";
function graph(canvas, rows, opt) {
  const { pick, show, selected, who, duration, cursor, marks } = opt;
  const box = canvas.getBoundingClientRect();
  if (!box.width) return;
  const ratio = Math.min(2, window.devicePixelRatio || 1),
    w = Math.round(box.width),
    hh = Math.round(box.height);
  if (canvas.width !== Math.round(w * ratio)) canvas.width = w * ratio;
  if (canvas.height !== Math.round(hh * ratio)) canvas.height = hh * ratio;
  const g = canvas.getContext("2d");
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, w, hh);
  const color = tint(who),
    values = rows.map((r, i) => pick(r, i, rows)),
    valid = values.filter(Number.isFinite),
    top = 22,
    base = hh - 5;
  g.font = "600 12px " + getComputedStyle(document.body).fontFamily;
  g.fillStyle = tint("dim");
  g.strokeStyle = tint("line");
  g.lineWidth = 1;
  g.beginPath();
  g.moveTo(0, base + 0.5);
  g.lineTo(w, base + 0.5);
  g.stroke();
  if (!valid.length) return g.fillText(t("noMeasurements"), 4, 14);
  const min = Math.min(...valid),
    max = Math.max(...valid);
  const x = (ms) => 6 + ((w - 12) * ms) / Math.max(1, duration);
  for (const mark of marks) {
    if (mark.kind === "gap" && mark.end > mark.time) {
      g.fillStyle = "rgba(244, 127, 91, .21)";
      g.fillRect(x(mark.time), top, Math.max(1, x(mark.end) - x(mark.time)), base - top);
    }
    if (mark.kind === "event") {
      g.fillStyle = tint("brand");
      g.fillRect(x(mark.time) - 1, top, 2, base - top);
    }
  }
  const y = (v) => base - ((base - top) * (v - min)) / Math.max(1, max - min);
  g.fillText("max " + show(max), 4, 13);
  g.textAlign = "right";
  g.fillText("min " + show(min), w - 4, 13);
  g.textAlign = "left";
  g.beginPath();
  let pen = false;
  values.forEach((v, i) => {
    if (!Number.isFinite(v)) return (pen = false);
    pen && !rows[i].gap ? g.lineTo(x(rows[i].time), y(v)) : g.moveTo(x(rows[i].time), y(v));
    pen = true;
  });
  g.strokeStyle = color;
  g.lineWidth = 2.5;
  g.lineJoin = "round";
  g.stroke();
  g.strokeStyle = tint("dim");
  g.lineWidth = 1;
  g.setLineDash([3, 3]);
  g.beginPath();
  g.moveTo(x(cursor), top - 4);
  g.lineTo(x(cursor), base);
  g.stroke();
  g.setLineDash([]);
  if (selected && Number.isFinite(pick(selected))) {
    g.fillStyle = tint("ink");
    g.strokeStyle = color;
    g.lineWidth = 2.5;
    g.beginPath();
    g.arc(x(selected.time), y(pick(selected)), 4.5, 0, Math.PI * 2);
    g.fill();
    g.stroke();
  }
}
const reactive = () => !!packet || nowData?.source === "telemachus";
const votes = (e, emoji) => (e.reactions?.[emoji] || 0) + (mine[e.id] === emoji ? 1 : 0);
async function react(e, emoji) {
  if (packet) {
    // The demo has no server, so the reaction lives only in this tab.
    mine[e.id] = mine[e.id] === emoji ? null : emoji;
    return drawHistory();
  }
  try {
    const r = await fetch("/api/v1/events/" + encodeURIComponent(e.id) + "/reaction", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Pato-Intent": "react" },
      body: JSON.stringify({ emoji }),
    });
    if (!r.ok) throw Error();
    await loadHistory();
  } catch {
    notice(() => t("reactionFail"));
  }
}
const replayClock = (ms) => {
  const seconds = Math.floor(ms / 1000);
  return [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, "0")).join(":");
};
const replayMetrics = {
  alt: ["agl_m", (v) => words(dist(v))],
  sea: ["alt_m", (v) => words(dist(v))],
  speed: ["speed_m_s", (v) => words(velo(v))],
  vertical: ["vspeed_m_s", (v) => words(velo(v))],
};

async function openReplay(e) {
  const request = ++replayRequest;
  stopPlay();
  try {
    const rows = packet ? packet.replays[e.id] : await get("/api/v1/events/" + encodeURIComponent(e.id) + "/replay");
    if (request !== replayRequest) return;
    const record = rows?.length ? PatoReplay.track(rows, e) : null;
    if (!record) throw Error();
    replay = record;
    replayEvent = e;
    replay.scaleHeight = Math.max(10, ...record.points.map(p => p.row.agl_m).filter(Number.isFinite));
    $("blackbox").classList.add("open");
    document.body.classList.add("boxopen");
    for (const id of ["replaybody", "closebox"]) $(id).hidden = false;
    $("scrub").max = replay.duration;
    $("scrub").value = replay.eventTime ?? replay.duration;
    $("scrub").disabled = !replay.duration;
    $("play").disabled = !replay.duration;
    $("replaymetric").value = replay.points.some(p => Number.isFinite(p.row.agl_m)) ? "alt" : "sea";
    replayMarks();
    scrub();
    drawHistory();
    $("blackbox").scrollIntoView({ block: "nearest" });
  } catch {
    if (request === replayRequest) notice(() => t("replayUnavailable"));
  }
}

function replayMarks() {
  const markName = (m) => m.kind === "gap" ? t("replayGap") :
    m.kind === "stage" ? t("replayStage", m.stage) : kindName(replayEvent.type);
  setHTML($("replaymarks"), h`${replay.marks.map(m => h`<li><button type="button" class="link" data-ms="${m.time}"><time class="mono">${replayClock(m.time)}</time>${markName(m)}</button></li>`)}
    ${replay.eventTime === null ? h`<li>${kindName(replayEvent.type)} · ${t("replayEventTimeUnknown")}</li>` : ""}`);
}

function scrub() {
  if (!replay || view !== "history" || document.hidden) return;
  const time = Number($("scrub").value);
  const point = PatoReplay.at(replay, time), s = point?.row;
  const clockText = replayClock(time) + " / " + replayClock(replay.duration);
  put($("replaytime"), clockText);
  $("scrub").setAttribute("aria-valuetext", clockText);
  const metadata = [ship(replayEvent), pname(replayEvent.player_id), replayEvent.body, kindName(replayEvent.type)].filter(Boolean);
  if (replayEvent.reverted) metadata.push(t("revertedAttempt"));
  metadata.push(s ? t("replaySampleTime", replayClock(point.time)) + " · UT " + fmt(s.game_ut, "s") : t("replayGap"));
  put($("replayinfo"), metadata.join(" · "));
  setHTML($("replaydata"), s ? h`${[
    [t("altitude"), words(dist(s.alt_m))],
    [t("speed"), words(velo(s.speed_m_s))],
    [t("aboveTerrain"), words(dist(s.agl_m))],
    [t("replayVertical"), words(velo(s.vspeed_m_s))],
    [t("fuel"), Number.isFinite(s.fuel_u) ? fmt(s.fuel_u, "") : "—"],
    [t("phaseShort"), sitName(s.situation)],
  ].map(([label, value]) => h`<div><dt>${label}</dt><dd>${value}</dd></div>`)}` : "");
  const who = replayEvent.player_id || followed;
  $("blackbox").dataset.player = who;
  const [field, format] = replayMetrics[$("replaymetric").value];
  graph($("replayplot"), replay.points, {
    pick: p => p.row[field], show: format, selected: point, who, cursor: time,
    duration: replay.duration, marks: replay.marks,
  });
  const sceneLabel = s ? t("replayMissingTerrain") :
    time === replay.eventTime ? kindName(replayEvent.type) + " · " + t("noMeasurements") : t("replayGap");
  PatoReplay.scene($("replayscene"), s?.agl_m, s?.throttle,
    time / Math.max(replay.duration, 1), replayCamera, sceneLabel, tint(who), replay.scaleHeight);
}

function stopPlay() {
  clearInterval(playTimer);
  playTimer = null;
  put($("play"), t("play"));
}
function seekReplay(time) {
  if (!replay) return;
  stopPlay();
  $("scrub").value = Math.max(0, Math.min(time, replay.duration));
  scrub();
}
$("scrub").oninput = () => seekReplay(Number($("scrub").value));
$("replayback").onclick = () => seekReplay(Number($("scrub").value) - 5000);
$("replaynext").onclick = () => seekReplay(Number($("scrub").value) + 5000);
$("replaymetric").onchange = scrub;
$("replaymarks").onclick = e => {
  const button = e.target.closest("button[data-ms]");
  if (button) seekReplay(Number(button.dataset.ms));
};
$("replayplot").onclick = e => {
  const box = $("replayplot").getBoundingClientRect();
  if (replay && box.width > 12) seekReplay((e.clientX - box.left - 6) / (box.width - 12) * replay.duration);
};
for (const camera of ["follow", "ground"]) {
  $("replay" + camera).onclick = () => {
    replayCamera = camera;
    for (const key of ["follow", "ground"]) $("replay" + key).setAttribute("aria-pressed", key === camera);
    scrub();
  };
}
$("play").onclick = () => {
  if (playTimer) return stopPlay();
  if (!replay?.duration) return;
  const bar = $("scrub");
  if (Number(bar.value) >= replay.duration) bar.value = 0;
  let time = Number(bar.value), previous = performance.now();
  put($("play"), t("pause"));
  playTimer = setInterval(() => {
    const now = performance.now();
    time += (now - previous) * Number($("replayrate").value);
    previous = now;
    bar.value = Math.min(Math.round(time), replay.duration);
    scrub();
    if (time >= replay.duration) stopPlay();
  }, 85);
};
$("closebox").onclick = () => {
  ++replayRequest;
  stopPlay();
  replay = replayEvent = null;
  $("blackbox").classList.remove("open");
  document.body.classList.remove("boxopen");
  for (const id of ["replaybody", "closebox"]) $(id).hidden = true;
  put($("replayinfo"), t("chooseRecord"));
  drawHistory();
};
function eventPhotoUrl(e) {
  return e.has_photo && !packet ? "/api/v1/events/" + encodeURIComponent(e.id) + "/photo" : null;
}
function eventCard(e) {
  known.set(e.id, e);
  const photo = eventPhotoUrl(e);
  return h`<article class="event ${e.player_id}${e.id === replayEvent?.id ? " playing" : ""}">
    <time class="tl-time" datetime="${e.real_timestamp || ""}"><b>${clock(e.real_timestamp)}</b><small>UTC</small></time>${node(e.type)}
    <div class="tl-card"><strong class="tl-kind">${kindName(e.type)}</strong><div class="tl-ship">${ship(e)}</div>
    <div class="meta"><span class="chip ${e.player_id}"><i></i>${pname(e.player_id)}</span><span>${[
      e.body,
      "UT " + fmt(e.game_ut, "s"),
      Number.isFinite(e.game_ut) ? kerbinDate(e.game_ut) : null,
      Number.isFinite(e.alt_m) ? t("altWord", fmt(e.alt_m, "m")) : null,
      Number.isInteger(e.stage) ? t("activeStage", e.stage) : null,
      Number.isFinite(e.touchdown_m_s) ? t("fellBefore", words(velo(e.touchdown_m_s))) : null,
    ]
      .filter(Boolean)
      .join(" · ")}</span></div>
    ${e.craft?.plan ? h`<p class="craft-plan"><strong>${t("craftPlan")}</strong> · ${e.craft.plan}</p>` : ""}
    ${e.reverted ? h`<span class="tag warn">${t("revertedAttempt")}</span>` : ""}
    ${photo ? h`<a class="event-photo" href="${photo}" target="_blank" rel="noopener"><img src="${photo}" loading="lazy" decoding="async" alt="${t("flightPhoto")} · ${ship(e)}"></a>` : ""}
    <div class="tl-actions"><button type="button" class="replaybtn" data-act="replay" data-id="${e.id}" data-fk="${e.id}">${t("replay")}</button>${
      !e.reverted && archive?.articles?.some((a) => a.event_id === e.id)
        ? h`<button type="button" class="replaybtn pressbtn" data-act="press" data-id="${e.id}" data-fk="${"pr" + e.id}">${icon("news")} ${t("pressSays")}</button>`
        : ""
    }${
      reactive()
        ? h`<span class="reactions">${EMOJI.map(
            (emoji) =>
              h`<button type="button" title="${t("reaction", emoji)}" data-act="react" data-id="${e.id}" data-emoji="${emoji}" data-fk="${e.id + emoji}" aria-pressed="${String(mine[e.id] === emoji)}">${glyph(emoji)} ${votes(e, emoji)}</button>`,
          )}</span>`
        : ""
    }</div></div></article>`;
}
function drawHistory() {
  if (!archive) return;
  const match = (e) =>
    (!$("who").value || $("who").value === e.player_id) &&
    (!$("kind").value || $("kind").value === e.type) &&
    (e.vessel_name || "").toLowerCase().includes($("ship").value.toLowerCase());
  const matching = archive.events.filter(match);
  const rows = matching.filter((e) => Boolean(e.reverted) === showReverted);
  const count = packet
    ? new Set(matching.filter((e) => e.reverted).map((e) => e.player_id + ":" + (e.attempt_id || e.id))).size
    : archive.reverted_count || 0;
  const toggle = $("reverted-toggle");
  toggle.hidden = !showReverted && !count;
  put(toggle, showReverted ? t("showCareer") : t("showReverted", count));
  setHTML(
    $("legend"),
    h`${["launch", "staging", "orbit", "flyby", "landing", "splashdown", "crash"].map(
      (k) => h`<button type="button" data-act="kind" data-kind="${k}" data-fk="${"k" + k}" title="${kindName(k)}" aria-pressed="${String($("kind").value === k)}">${kindIcon(k)}<span>${briefName(k)}</span></button>`,
    )}`,
  );
  const nodes = [];
  let heading = "";
  for (const e of rows) {
    const date = e.real_timestamp ? day(e.real_timestamp, true) : "";
    if (date !== heading) nodes.push(h`<h3 class="tl-day">${(heading = date)}</h3>`);
    nodes.push(eventCard(e));
  }
  setHTML($("timeline"), nodes.length ? h`${nodes}` : h`<p class="subtle">${t("noMatch")}</p>`);
  $("prev").disabled = page === 0;
  $("next").disabled = !archive.has_more || !!packet;
  setHTML(
    $("sessions"),
    archive.sessions.length
      ? h`${archive.sessions.map((s) => {
          const stats = archive.records.filter((r) => r.player === s.player && r.sid === s.sid);
          return h`<div class="session ${s.player}"><strong><span class="chip ${s.player}"><i></i>${pname(s.player)}</span><span>${when(s.first * 1000)}</span></strong><span class="meta">${stats.map((r) => kindName(r.kind) + " ×" + r.n).join(" · ") || t("noConfirmed")}</span></div>`;
        })}`
      : h`<p class="subtle">${t("noSessions")}</p>`,
  );
  if (achData) return drawAchievements();
  setHTML(
    $("patches"),
    h`${PLAYERS.map((p) => h`<div class="patchrow ${p}"><strong>${t("achievements", pname(p))}</strong><div class="patchset">${["launch", "orbit", "landing", "splashdown"].map((kind) => {
      const n = (archive.totals || []).find((r) => r.player === p && r.kind === kind)?.n || 0;
      return h`<div class="medal${n ? " earned" : ""}">${node(kind)}<span>${t("m." + kind)}</span><small>${n ? "×" + n : t("notYet")}</small></div>`;
    })}</div></div>`)}`,
  );
}
/* ---------- achievements ---------- */
let achData = null;
const ACH_ICON = { milestone: "launch", exploration: "landing", volume: "staging", skill: "landing",
  humour: "crash", engineering: "docking", agency: "orbit" };
async function loadAchievements() {
  if (packet) return;
  try {
    achData = await get("/api/v1/achievements");
    drawAchievements();
  } catch {
    /* The chronicle's own patches stay in place. */
  }
}
function drawAchievements() {
  const li = lang === "en" ? "en" : "pl";
  const owners = ["p1", "p2", "agency"];
  const got = (x) => Object.values(x.progress).some((p) => p.unlocked);
  const items = [...achData.items].sort((a, b) => (got(b) - got(a)) || (a.status === "pending") - (b.status === "pending"));
  const done = achData.items.filter(got).length;
  setHTML($("patches"), h`<p class="subtle">${t("achSince", day(achData.activated, true))} · ${t("achCount", done, achData.items.length)}</p>
    <div class="achset">${items.map((x) => {
      const secret = !x.name;
      const who = owners.filter((o) => x.progress[o]);
      return h`<div class="achcard${got(x) ? " earned" : ""}${x.status === "pending" ? " pending" : ""}" title="${secret ? t("achHiddenHint") : x.description[li]}">
        ${kindIcon(ACH_ICON[x.category] || "orbit")}
        <div><b>${secret ? t("achHidden") : x.name[li]}</b>
        <small>${x.status === "pending" ? t("achPending") : secret ? t("achHiddenHint") : x.description[li]}</small>
        <span class="achwho">${who.map((o) => {
          const p = x.progress[o];
          const label = o === "agency" ? t("achAgency") : pname(o);
          const state = p.unlocked ? day(p.unlocked, true) : x.target > 1 ? p.value + "/" + x.target : t("notYet");
          return h`<span class="chip ${o === "agency" ? "" : o}${p.unlocked ? " on" : ""}"><i></i>${label} · ${state}</span>`;
        })}</span></div></div>`;
    })}</div>`);
}
function showReplay(e) {
  for (const id of ["who", "kind", "ship"]) $(id).value = "";
  go("history");
  openReplay(e);
}

/* ---------- newspapers ---------- */
// An authentic frame from the game and an editorial illustration never look
// alike: the frame carries a "photo" badge and who flew, the drawing says it
// is fiction. The server decides what each column leads with (media_lead).
const PHOTO_KINDS = new Set(["launch", "orbit", "landing", "splashdown", "crash"]);
const LONG_TIERS = new Set(["feature", "special", "summary"]);
function artUrl(id, digest) {
  if (!id || !digest) return null;
  return packet ? packet.artwork?.[id] || null : `/api/v1/press/media/${encodeURIComponent(id)}/${encodeURIComponent(digest)}`;
}
function figureText(kind, event) {
  return kind === "photo"
    ? { badge: t("photoBadge"), caption: t("photoNote", pname(event.player_id), when(event.real_timestamp)), alt: t("photoBadge") + " · " + ship(event) }
    : { badge: t("artBadge"), caption: t("artNote"), alt: t("illustration") };
}
function pressFigure(kind, url, event, fallback = null, small = false) {
  if (!url) return "";
  const own = figureText(kind, event),
    alt = fallback ? figureText(fallback[0], fallback[2] || event) : null;
  return h`<figure class="press-figure ${kind === "photo" ? "is-photo" : "is-art"}${small ? " small" : ""}"><span class="media-badge">${own.badge}</span><img class="pack-image" alt="${own.alt}" loading="lazy" decoding="async"
    src="${url}" data-fallback-src="${fallback?.[1] || ""}" data-fallback-kind="${fallback?.[0] || ""}" data-fallback-badge="${alt?.badge || ""}"
    data-fallback-caption="${alt?.caption || ""}" data-fallback-alt="${alt?.alt || ""}"><figcaption>${own.caption}</figcaption></figure>`;
}
function extrasBlock(text) {
  return (text.extras || []).map((x) => {
    const art = x.format === "ad" ? artUrl(x.media_id, x.media_digest) : null;
    return h`<aside class="press-extra ${x.format}${x.role === "facts" ? " facts" : ""}">${x.format === "ad" ? h`<span class="extra-badge">${t("adBadge")}</span>` : ""}${
      art ? h`<img class="pack-image ad-image" alt="${t("adBadge") + " · " + x.title}" loading="lazy" decoding="async" src="${art}" data-fallback-src="">` : ""
    }${x.title ? h`<b>${x.title}</b>` : ""}<p>${x.text}</p></aside>`;
  });
}
// A running story: its title, this part, and links to the earlier parts.
// An earlier part on an older page of the archive is fetched page by page.
const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"];
function seriesBar(article) {
  const s = article.series;
  if (!s) return "";
  const links = (s.refs || []).map(
    (n, i) => h`${i ? ", " : ""}<button type="button" class="link" data-act="issue" data-n="${String(n)}">${t("seriesIssue", n)}</button>`,
  );
  const title = (lang === "en" ? s.title.en : s.title.pl) || "";
  return h`<nav class="series-bar" aria-label="${title}"><b>${title}</b> · ${t("seriesPart", ROMAN[s.part - 1] || s.part)}${
    s.closed ? " · " + t("seriesClosed") : ""}${links.length ? h` · ${t("seriesEarlier")} ${links}` : ""}</nav>`;
}
// Where an earlier issue is printed: an edition on this page of the archive, or null.
let printedIds = new Set();
function issueAnchor(n) {
  if (!archive) return null;
  const hit = (id) => id && printedIds.has(id);
  const a = archive.articles.find((x) => x.issue === n && hit(x.event_id));
  const s = (archive.summaries || []).find((x) => x.issue === n && hit(x.facts?.id));
  return a ? a.event_id : s ? s.facts.id : null;
}
function issueLinks(article) {
  const seriesRefs = new Set(article.series?.refs || []);
  const refs = [...new Set(article.refs || [])].filter((n) => n !== article.issue && !seriesRefs.has(n));
  if (!refs.length) return "";
  return h`<p class="issue-refs">${refs.map((n) => {
    const id = issueAnchor(n);
    // The API serves an issue only within its archive page; an older one is named, not linked.
    return id
      ? h`<button type="button" class="issue-ref" data-act="issue" data-id="${id}" data-fk="${"r" + n + article.event_id}">${t("openIssue", n)} →</button>`
      : h`<span class="issue-ref off">${t("issueElsewhere", n)}</span>`;
  })}</p>`;
}
// A column read as a story: lead, body, a quoted speaker, a callback to an earlier
// issue, and the closing line. blocks repeat paragraphs with each one's part.
function columnBody(article, text, gallery) {
  const blocks =
    text.blocks?.length === text.paragraphs.length
      ? text.blocks
      : text.paragraphs.map((p, i) => ({ role: i ? "body" : "lead", text: p }));
  const at = Math.min(2, blocks.length);
  const out = [];
  let archived = false;
  blocks.forEach((b, i) => {
    if (gallery && i === at) out.push(gallery);
    if (b.role === "quote") {
      const said = b.speaker ? b.text.replace(new RegExp("\\s*[–—-]\\s*" + b.speaker.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*$"), "") : b.text;
      out.push(h`<blockquote class="press-quote"><p>${said}</p>${b.speaker ? h`<cite>${b.speaker}</cite>` : ""}</blockquote>`);
    } else if (b.role === "memory") {
      archived = true;
      out.push(h`<aside class="press-memory"><h4>${t("fromArchive")}</h4><p>${b.text}</p>${issueLinks(article)}</aside>`);
    } else out.push(h`<p class="${"role-" + b.role}">${b.text}</p>`);
  });
  if (gallery && at === blocks.length) out.push(gallery);
  const links = issueLinks(article);
  if (!archived && links) out.push(h`<aside class="press-memory"><h4>${t("fromArchive")}</h4>${links}</aside>`);
  return out;
}
function paper(article, event, figures = []) {
  const official = article.editorial_voice === "PATO Official",
    v = official ? "o." : "t.",
    text = articleText(article),
    [lead, ...gallery] = figures.filter(Boolean);
  // Extra pictures of a long story sit between its paragraphs, not on top of each other.
  const body = columnBody(article, text, gallery.length ? h`<div class="press-gallery">${gallery}</div>` : null);
  const place = (event.body || "Kerbin") + ", " + (event.real_timestamp ? day(event.real_timestamp) : t("undated"));
  return h`<section class="press-column ${official ? "official" : "times"}${LONG_TIERS.has(article.tier) ? " long" : ""}">
    <div class="mastblock">${official ? h`<svg class="crest" viewBox="0 0 64 64" aria-hidden="true"><use href="#duck"/></svg>` : ""}<h2 class="masthead">${article.editorial_voice}</h2><div class="tagline">${t(v + "tagline")}</div></div>
    <div class="dateline"><span>${article.issue ? place + " · " + t("issueNo", article.issue) : place}</span><span class="tag-satire">${t(v + "satire")}</span></div>
    <div class="kicker">${L[v + event.type] ? t(v + event.type) : ""}</div>${seriesBar(article)}
    <h3>${text.satire}</h3>${lead || ""}${body}${extrasBlock(text)}
    ${official ? h`<svg class="seal" viewBox="0 0 120 120" aria-hidden="true">${new Raw(SEAL(t("seal")))}</svg>` : ""}<div class="signoff">${t(v + "foot")}</div></section>`;
}
// Pictures for each column of one edition. A report on a flight leads with the
// game's own frame, put in the agency's bulletin first; a column about the
// agency's institutions leads with its illustration. Long stories get more.
function columnFigures(cols, event, photo) {
  const times = cols.find((a) => a.editorial_voice === "The Kerbin Times");
  const tier = cols[0]?.tier;
  const long = LONG_TIERS.has(tier);
  const lead = (a) => (event.type === "crash" ? "photo" : a.media_lead || (PHOTO_KINDS.has(event.type) ? "photo" : "illustration"));
  // Older editions stored one picture for both columns: it stays in the Times.
  const own = (a) => (a === times || !times || a.media_id !== times.media_id ? artUrl(a.media_id, a.media_digest) : null);
  const order = [...cols].sort((a, b) => (a.editorial_voice === "PATO Official" ? -1 : 0) - (b.editorial_voice === "PATO Official" ? -1 : 0));
  const photoAt = photo ? order.find((a) => lead(a) === "photo") : null;
  const out = new Map();
  for (const a of cols) {
    const art = own(a),
      figs = [];
    if (a === photoAt) {
      figs.push(pressFigure("photo", photo, event, art ? ["art", art] : null));
      if (long && art) figs.push(pressFigure("art", art, event, null, true));
    } else if (art) {
      figs.push(pressFigure("art", art, event, photo && !photoAt && !long && a === (times || cols[0]) ? ["photo", photo] : null));
    }
    for (const m of a.media_more || []) figs.push(pressFigure("art", artUrl(m.media_id, m.media_digest), event, null, true));
    out.set(a, figs.filter(Boolean));
  }
  if (photo && !photoAt) {
    // No column leads with the frame: the Times still prints it, after its own picture.
    const figs = out.get(times || cols[0]);
    if (figs && (!figs.length || long)) figs.push(pressFigure("photo", photo, event, null, figs.length > 0));
  }
  return out;
}
function crashAnalysis(event) {
  const a = event.analysis;
  if (!a) return "";
  const number = (value) => value.toLocaleString(loc(), { maximumFractionDigits: 2 });
  const result = t("crash." + a.cause);
  const rows = [
    [t("crashImpact"), Number.isFinite(a.impact_m_s) ? number(a.impact_m_s) + " m/s (" + Math.round(a.impact_m_s * 3.6) + " km/h)" : null],
    [t("crashTolerance"), Number.isFinite(a.tolerance_m_s) ? number(a.tolerance_m_s) + " m/s" : null],
    [t("crashRatio"), a.tolerance_m_s > 0 && Number.isFinite(a.impact_m_s) ? "×" + number(a.impact_m_s / a.tolerance_m_s) : null],
    [t("crashLastSpeed"), Number.isFinite(a.speed_m_s) ? number(a.speed_m_s) + " m/s" : null],
    [t("crashVertical"), Number.isFinite(a.vspeed_m_s) ? number(a.vspeed_m_s) + " m/s" : null],
    [t("crashLastAltitude"), Number.isFinite(a.agl_m) ? number(a.agl_m) + " m" : null],
    [t("crashLastStage"), Number.isInteger(a.stage) ? String(a.stage) : null],
  ].filter(([, value]) => value != null);
  return h`<section class="press-analysis"><h3>${t("crashAnalysis")}</h3><p>${result}</p>
    ${rows.length ? h`<dl>${rows.map(([label, value]) => h`<div><dt>${label}</dt><dd>${value}</dd></div>`)}</dl>` : ""}
    <small>${a.sample_at ? t("crashSample", when(a.sample_at), a.sample_count) : t("crashNoSample")}</small></section>`;
}
// The public demo draws its own picture when an edition carries none.
function demoPicture(cols, figures, kind) {
  const lead = cols.find((a) => a.editorial_voice === "The Kerbin Times") || cols[0];
  if (!packet || !lead || cols.some((a) => figures.get(a)?.length)) return;
  const shown = L["cap." + kind] ? kind : "orbit";
  figures.set(lead, [h`<figure class="press-figure is-art">${crop(shown, t("cap." + shown))}<figcaption>${t("illustration")}</figcaption></figure>`]);
}
// On a phone an edition with both papers shows one at a time; the choice stays with the edition.
const pressPick = new Map();
const voiceKey = (a) => (a.editorial_voice === "PATO Official" ? "official" : "times");
// Until the reader chooses, a phone opens the paper that holds the only picture.
function defaultPick(cols, figures) {
  const pictured = cols.filter((a) => figures.get(a)?.length);
  return pictured.length === 1 ? voiceKey(pictured[0]) : "official";
}
function paperSwitch(id, cols, figures) {
  if (cols.length < 2) return "";
  const pick = pressPick.get(id) || defaultPick(cols, figures);
  const order = [...cols].sort((a, b) => (voiceKey(a) === "official" ? -1 : 1) - (voiceKey(b) === "official" ? -1 : 1));
  return h`<div class="press-switch" role="group" aria-label="${t("pressSwitch")}">${order.map(
    (a) => h`<button type="button" data-act="paper" data-id="${id}" data-paper="${voiceKey(a)}" data-fk="${"w" + voiceKey(a) + id}" aria-pressed="${String(pick === voiceKey(a))}">${a.editorial_voice}</button>`,
  )}</div>`;
}
const pickAttr = (id, cols, figures) => (cols.length > 1 ? pressPick.get(id) || defaultPick(cols, figures) : "");
function spread(event) {
  known.set(event.id, event);
  const cols = archive.articles.filter((a) => a.event_id === event.id);
  const expedition = cols.some((a) => a.cover_step);
  const figures = columnFigures(cols, event, eventPhotoUrl(event));
  if (!expedition) demoPicture(cols, figures, event.type);
  const facts = [
    [t("fPilot"), pname(event.player_id)],
    [t("fPlace"), event.body],
    [t("fTime"), when(event.real_timestamp)],
    [t("fGame"), Number.isFinite(event.game_ut) ? "UT " + fmt(event.game_ut, "s") + " · " + kerbinDate(event.game_ut) : null],
    [t("fAlt"), !["crash", "flyby"].includes(event.type) && Number.isFinite(event.alt_m) ? fmt(event.alt_m, "m") : null],
    [t("fFall"), Number.isFinite(event.touchdown_m_s) ? words(velo(event.touchdown_m_s)) : null],
  ].filter(([, v]) => v);
  return h`<article class="press-spread ${event.player_id}" id="${"ed-" + event.id}" data-pick="${pickAttr(event.id, cols, figures)}">
    <header class="press-dispatch">${node(event.type)}<div class="dispatch-text"><div class="tag-fact">${expedition ? t("expeditionCover") : t("dispatch")}${event.reverted ? " · " + t("revertedAttempt") : ""}</div><h2><span>${kindName(event.type)}</span> · ${ship(event)}</h2>
    <dl class="facts">${facts.map(([a, b]) => h`<div><dt>${a}</dt><dd>${b}</dd></div>`)}</dl>
    <button type="button" class="link" data-act="replay" data-id="${event.id}" data-fk="${"p" + event.id}">${t("toRecord")}</button></div></header>
    ${event.type === "crash" ? crashAnalysis(event) : ""}${paperSwitch(event.id, cols, figures)}
    <div class="press-columns">${cols.map((a) => paper(a, event, figures.get(a)))}</div></article>`;
}
// An edition looked for on other pages of the archive: an issue number { n } or an event { id, at }.
let seeking = null;
function flashIssue(target, paged = false) {
  target.scrollIntoView({ behavior: paged || matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  target.classList.remove("flash");
  void target.offsetWidth;
  target.classList.add("flash");
}
function seekIssue(want, paged = false) {
  const byIssue = want.n != null,
    id = byIssue ? issueAnchor(want.n) : printedIds.has(want.id) ? want.id : null,
    target = id && document.getElementById("ed-" + id);
  seeking = null;
  if (target) return flashIssue(target, paged);
  if (packet || !archive) return;
  // Pages run from the newest: compare with this page's issue numbers or edition times.
  const marks = byIssue
    ? archive.articles.map((a) => a.issue).filter(Number.isFinite)
    : archive.events.filter((e) => printedIds.has(e.id)).map(eventSeconds).filter(Number.isFinite);
  const wanted = byIssue ? want.n : want.at;
  if (!marks.length || !Number.isFinite(wanted) || (byIssue && (!Number.isInteger(wanted) || wanted < 1))) return;
  const step = wanted < Math.min(...marks) && archive.has_more ? 1 : wanted > Math.max(...marks) && page > 0 ? -1 : 0;
  // No step, or one back the way the search came: the edition is gone (reverted or dropped).
  if (!step || step === -(want.dir || 0)) return;
  page += step;
  seeking = { ...want, dir: step };
  loadHistory();
}
const eventSeconds = (e) => (e.real_timestamp ? Date.parse(e.real_timestamp) / 1000 : NaN);
// Evening summaries, one per edition number, with the window they cover.
function summaryEditions() {
  const by = new Map();
  for (const a of archive.summaries || []) {
    if (!a.facts?.id) continue;
    if (!by.has(a.facts.id)) by.set(a.facts.id, []);
    by.get(a.facts.id).push(a);
  }
  return [...by.values()].map((cols) => ({ id: cols[0].facts.id, end: cols[0].facts.end, start: cols[0].facts.start, cols }));
}
function summarySpread(edition) {
  const f = edition.cols[0].facts;
  const event = { id: edition.id, type: "summary", real_timestamp: Number.isFinite(f.end) ? new Date(f.end * 1000).toISOString() : null };
  // The evening's own frames: authentic photos of the flights it sums up.
  const frames = archive.events
    .filter((e) => !e.reverted && e.has_photo && eventSeconds(e) >= f.start - 120 && eventSeconds(e) <= f.end + 120)
    .slice(0, 3);
  const figures = columnFigures(edition.cols, event, null);
  demoPicture(edition.cols, figures, "summary");
  const counts = [["launches", "launch"], ["orbits", "orbit"], ["landings", "landing"], ["splashdowns", "splashdown"]]
    .map(([label, k]) => [t(label), f.counts?.[k] ?? 0]);
  return h`<article class="press-spread summary" id="${"ed-" + edition.id}" data-pick="${pickAttr(edition.id, edition.cols, figures)}">
    <header class="press-dispatch"><span class="tl-node summary-node" aria-hidden="true">☾</span><div class="dispatch-text"><div class="tag-fact">${t("summaryLead")}</div><h2><span>${t("summaryKind")}</span> · ${event.real_timestamp ? day(event.real_timestamp) : t("undated")}</h2>
    <dl class="facts">${counts.map(([a, b]) => h`<div><dt>${a}</dt><dd>${String(b)}</dd></div>`)}${
      f.players?.length ? h`<div><dt>${t("summaryPlayers")}</dt><dd>${f.players.join(", ")}</dd></div>` : ""
    }</dl></div></header>
    ${frames.length ? h`<section class="press-frames" aria-label="${t("summaryPhotos")}"><h3>${t("summaryPhotos")}</h3><div class="press-gallery">${frames.map((e) => pressFigure("photo", eventPhotoUrl(e), e, null, true))}</div></section>` : ""}
    ${paperSwitch(edition.id, edition.cols, figures)}<div class="press-columns">${edition.cols.map((a) => paper(a, event, figures.get(a)))}</div></article>`;
}
$("press").addEventListener("error", ({ target }) => {
  if (!(target instanceof HTMLImageElement) || !target.classList.contains("pack-image")) return;
  const d = target.dataset;
  const figure = target.closest("figure, .press-extra");
  if (!d.fallbackSrc) {
    if (figure?.tagName === "FIGURE") figure.remove();
    else target.remove();
    return;
  }
  const src = d.fallbackSrc;
  figure.classList.toggle("is-photo", d.fallbackKind === "photo");
  figure.classList.toggle("is-art", d.fallbackKind !== "photo");
  put(figure.querySelector(".media-badge"), d.fallbackBadge);
  put(figure.querySelector("figcaption"), d.fallbackCaption);
  target.alt = d.fallbackAlt;
  for (const key of ["fallbackSrc", "fallbackKind", "fallbackBadge", "fallbackCaption", "fallbackAlt"]) delete d[key];
  target.src = src;
}, true);
function drawNews() {
  if (!archive) return;
  // A stage separation is a chronicle entry without an edition of its own.
  const printed = archive.events.filter((e) => !e.reverted && archive.articles.some((a) => a.event_id === e.id));
  const evenings = summaryEditions();
  if (!changed("press", [lang, printed.map((e) => [e.id, e.has_photo]), archive.articles.map((a) => a.media_digest), evenings.map((s) => s.id)])) return;
  // Summaries stand in the stream where their evening ended, within this page.
  const times = printed.map(eventSeconds).filter(Number.isFinite);
  const oldest = times.length ? Math.min(...times) : -Infinity,
    newest = times.length ? Math.max(...times) : Infinity;
  const shown = evenings.filter((s) => !times.length || (s.end >= oldest && (page === 0 || s.end <= newest)));
  const items = [
    ...printed.map((e) => ({ at: eventSeconds(e), e })),
    ...shown.map((s) => ({ at: s.end, s })),
  ].sort((a, b) => (b.at || 0) - (a.at || 0));
  printedIds = new Set(items.map((i) => (i.s ? i.s.id : i.e.id)));
  setHTML($("press"), items.length ? h`${items.map((i) => (i.s ? summarySpread(i.s) : spread(i.e)))}` : h`<p class="subtle">${t("firstEdition")}</p>`);
  setHTML(
    $("pressindex"),
    h`${items.map((i) =>
      i.s
        ? h`<button type="button" class="indexchip summary" data-act="edition" data-id="${i.s.id}" data-fk="${"i" + i.s.id}"><span class="summary-icon" aria-hidden="true">☾</span><span>${t("summaryKind")}</span><small>${clock(new Date(i.s.end * 1000).toISOString())}</small></button>`
        : h`<button type="button" class="indexchip ${i.e.player_id}" data-act="edition" data-id="${i.e.id}" data-fk="${"i" + i.e.id}">${kindIcon(i.e.type)}<span>${kindName(i.e.type) + " · " + ship(i.e)}</span><small>${clock(i.e.real_timestamp)}</small></button>`,
    )}`,
  );
  edgeFade($("pressindex"));
}
// A row that scrolls sideways fades out at the edge that has more behind it.
function edgeFade(el) {
  const more = el.scrollWidth - el.clientWidth;
  el.classList.toggle("fade-start", more > 4 && el.scrollLeft > 4);
  el.classList.toggle("fade-end", more > 4 && el.scrollLeft < more - 4);
}
$("pressindex").addEventListener("scroll", (e) => edgeFade(e.currentTarget), { passive: true });
addEventListener("resize", () => edgeFade($("pressindex")));

/* ---------- views and input ---------- */
function drawView() {
  drawTop();
  if (view === "overview") drawOverview();
  else if (view === "tracker") drawTracker();
  else if (view === "broadcast") drawBroadcast();
  else if (view === "missions") drawMissions();
  else if (view === "history") drawHistory();
  else if (view === "news") drawNews();
}
function show(id, scroll = true) {
  if (!VIEWS.includes(id)) id = "overview";
  if (id !== "broadcast") {
    clearLaunch();
    glance = null;
  }
  if (view === "history" && id !== "history") {
    ++replayRequest;
    stopPlay();
  }
  view = id;
  for (const key of VIEWS) $("view-" + key).hidden = key !== id;
  for (const b of document.querySelectorAll("[data-nav]"))
    if (b.dataset.nav === id) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  document.body.dataset.view = id;
  put($("title"), t("v." + id));
  document.title = "PATO LIVE · " + t("v." + id);
  page = 0;
  showReverted = false;
  if (id !== "news") seeking = null;
  // The address names a view, and each view has the same id, so the browser would scroll to it.
  if (scroll) {
    scrollTo(0, 0);
    requestAnimationFrame(() => scrollTo(0, 0));
  }
  drawView();
  loadHistory();
  if (["missions", "overview", "broadcast"].includes(id)) loadMission();
  if (id === "overview" || id === "broadcast") loadEvening();
  if (id === "tracker") { loadScience(); loadScans(); }
  if (id === "history") {
    loadAchievements();
    if (replay) scrub();
  }
  if (id === "broadcast" && nowData) loadFlightPlan(broadcastPilot());
}
function go(id) {
  if (location.hash !== "#" + id) history.pushState(null, "", "#" + id);
  show(id);
}
addEventListener("popstate", () => show(location.hash.slice(1)));
function buildNav() {
  setHTML(
    $("nav"),
    h`${VIEWS.map((v) => h`<button type="button" data-nav="${v}" ${v === view ? new Raw('aria-current="page"') : ""}>${icon(v)}<span>${t("v." + v)}</span></button>`)}`,
  );
  setHTML(
    $("tabbar"),
    h`${TABS.map((v) => h`<button type="button" data-nav="${v}" ${v === view ? new Raw('aria-current="page"') : ""}>${icon(v)}<span>${L["tab." + v] ? t("tab." + v) : t("v." + v)}</span></button>`)}`,
  );
}
document.addEventListener("click", (ev) => {
  const el = ev.target.closest("[data-nav],[data-go],[data-act],[data-lang],[data-view-link]");
  if (!el) return;
  if (el.dataset.viewLink) {
    ev.preventDefault();
    return go(el.dataset.viewLink);
  }
  if (el.dataset.nav) return go(el.dataset.nav);
  if (el.dataset.go) return go(el.dataset.go);
  if (el.dataset.lang) return setLang(el.dataset.lang, true);
  const act = el.dataset.act,
    p = el.dataset.p;
  // The card just pressed now shows the other pilot, so the second tap of a double tap
  // would switch straight back. The keyboard sends no tap count and is never held up.
  if (act === "broadcast-follow") {
    if (ev.detail && Date.now() - switchedAt < 500) return;
    switchedAt = Date.now();
  }
  if (act === "plan-save" || act === "plan-clear") {
    const pilot = broadcastPilot(), row = nowData?.players[pilot];
    if (!row) return;
    const plan = activeBroadcastPlan(pilot, row);
    if (act === "plan-clear") savedCourses.delete(pilot);
    else if (plan) savedCourses.set(pilot, plan);
    drawFlightPlan(pilot, row, plan);
  } else if (act === "replay") {
    const e = known.get(el.dataset.id);
    if (e) view === "history" ? openReplay(e) : showReplay(e);
  } else if (act === "story-reverted") {
    storyOpen = !storyOpen;
    drawSession();
  } else if (act === "react") {
    const e = known.get(el.dataset.id);
    if (e) react(e, el.dataset.emoji);
  } else if (act === "mission-pick") {
    const solo = el.dataset.kind === SOLO_MISSION;
    if (!solo) duoChoice = el.dataset.kind;
    drawMissions();
    const card = $(solo ? "mission-solo" : "mission-duo");
    card?.focus({ preventScroll: true });
    card?.scrollIntoView({ block: "start" });
  } else if (act === "mission-pilot") {
    soloPilot = p;
    drawMissions();
  } else if (act === "mission-start" || act === "mission-abandon") {
    mutateMission(el.dataset.kind || null);
  } else if (act === "mission-refresh") {
    loadMission();
  } else if (act === "passport-owner") {
    passportOwner = p || "";
    drawRecord();
  } else if (act === "mission-atlas") {
    const { tab, body, biome, layer } = el.dataset;
    if (tab === "science") {
      scienceTarget = { body, biome };
      scienceData = null;
      $("science-left").checked = true;
    } else if (tab === "scans") {
      scanTarget = body;
      $("scan-layer").value = layer || "0";
    }
    selectAtlasTab(tab, false);
    go("tracker");
    if (tab === "map" && body) atlas?.focusBody(body);
  } else if (act === "tracking-pilot") {
    trackingPilot = p || "";
    if (p) followed = p;
    drawTracker();
  } else if (act === "tracking-orbit") {
    atlas?.selectObject(el.dataset.key);
  } else if (act === "follow") {
    followed = p;
    chosen = true;
    zoom = null;
    drawView();
  } else if (act === "broadcast-follow") {
    selectBroadcastPilot(p);
    drawView();
    // The button just used may be gone. The keyboard goes on from the pilot now shown.
    if (!ev.detail && !document.activeElement?.matches("button:not([hidden] *)")) $("bc-operator").focus({ preventScroll: true });
    loadFlightPlan(p);
  } else if (act === "watch") {
    go("broadcast");
    selectBroadcastPilot(p);
    drawView();
    loadFlightPlan(p);
  } else if (act === "mapof") {
    followed = p;
    chosen = true;
    zoom = null;
    go("tracker");
  } else if (act === "zoom") {
    zoom = el.dataset.z;
    drawTracker();
  } else if (act === "vessel") {
    $("who").value = p;
    $("kind").value = "";
    $("ship").value = el.dataset.name || "";
    go("history");
  } else if (act === "kind") {
    $("kind").value = $("kind").value === el.dataset.kind ? "" : el.dataset.kind;
    page = 0;
    loadHistory();
  } else if (act === "sheet") {
    $("tr").classList.toggle("open");
    drawTracker();
  } else if (act === "press") {
    // Open the paper at this event's edition: show() loads the newest page, and
    // the search goes on from there to the page that prints it.
    const id = el.dataset.id,
      e = known.get(id) || archive?.events.find((x) => x.id === id);
    if (location.hash !== "#news") history.pushState(null, "", "#news");
    seeking = id ? { id, at: e ? eventSeconds(e) : NaN } : null;
    show("news", false);
    scrollTo(0, 0);
  } else if (act === "kind-history") {
    $("who").value = "";
    $("ship").value = "";
    $("kind").value = el.dataset.kind;
    go("history");
  }
  else if (act === "edition") {
    document.getElementById("ed-" + el.dataset.id)?.scrollIntoView({ behavior: "smooth", block: "start" });
    el.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  else if (act === "paper") {
    const spreadEl = document.getElementById("ed-" + el.dataset.id);
    if (!spreadEl) return;
    pressPick.set(el.dataset.id, el.dataset.paper);
    spreadEl.dataset.pick = el.dataset.paper;
    for (const b of spreadEl.querySelectorAll(".press-switch button")) b.setAttribute("aria-pressed", String(b.dataset.paper === el.dataset.paper));
    // The other paper starts from its masthead, just under the switch, still in this edition.
    const bar = spreadEl.querySelector(".press-switch").getBoundingClientRect();
    const start = spreadEl.querySelector(".press-columns").getBoundingClientRect().top;
    if (start < bar.bottom) scrollBy(0, start - bar.bottom - 8);
  } else if (act === "issue") {
    if (el.dataset.n) seekIssue({ n: Number(el.dataset.n) });
    else {
      const target = document.getElementById("ed-" + el.dataset.id);
      if (target) flashIssue(target);
    }
  }
});
// Fun Lab: five quick taps on the patch and the duck does a barrel roll,
// which the Press Office then denies. Nothing is stored.
{
  let taps = [];
  document.querySelector(".brand").addEventListener("click", () => {
    const now2 = Date.now();
    taps = [...taps.filter((x) => now2 - x < 2500), now2];
    if (taps.length < 5) return;
    taps = [];
    const patch = document.querySelector(".brand .patch");
    patch.classList.remove("roll");
    void patch.getBoundingClientRect();
    patch.classList.add("roll");
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) notice(() => t("duckDenial"), "duck");
    else setTimeout(() => notice(() => t("duckDenial"), "duck"), 900);
    setTimeout(() => $("notice").className === "duck" && notice(""), 9000);
  });
}
$("tr-list-btn").onclick = () => $("tr").classList.toggle("lists");
$("bc-full").onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else $("view-broadcast").requestFullscreen?.().catch(() => {});
};
for (const id of ["who", "kind", "ship"])
  $(id).oninput = () => {
    page = 0;
    loadHistory();
  };
$("reverted-toggle").onclick = () => {
  showReverted = !showReverted;
  page = 0;
  loadHistory();
};
$("prev").onclick = () => {
  page = Math.max(0, page - 1);
  loadHistory();
};
$("next").onclick = () => {
  page++;
  loadHistory();
};

/* ---------- language and theme ---------- */
function applyStatic() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll("[data-i18n]")) put(el, t(el.dataset.i18n));
  for (const el of document.querySelectorAll("[data-i18n-aria]")) el.setAttribute("aria-label", t(el.dataset.i18nAria));
  for (const el of document.querySelectorAll("[data-i18n-title]")) el.title = t(el.dataset.i18nTitle);
  for (const el of document.querySelectorAll("[data-i18n-placeholder]")) el.placeholder = t(el.dataset.i18nPlaceholder);
  for (const id of PLAYERS) document.querySelector('#who option[value="' + id + '"]').textContent = pname(id);
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", b.dataset.lang === lang);
  if (!replayEvent) put($("replayinfo"), t("chooseRecord"));
  else replayMarks();
  if (noticeText) $("notice").textContent = noticeText();
  put($("play"), playTimer ? t("pause") : t("play"));
  buildNav();
  setTheme(document.documentElement.dataset.theme);
}
function setLang(l, keep) {
  lang = l === "en" ? "en" : "pl";
  if (keep)
    try {
      localStorage.setItem("pato-lang", lang);
    } catch {}
  applyStatic();
  put($("title"), t("v." + view));
  document.title = "PATO LIVE · " + t("v." + view);
  drawView();
  if (replay) scrub();
  if (view === "tracker" && atlasTab === "scans") drawScans();
}
const THEMES = { control: "Mission Control", retro: "Retro" };
function setTheme(name, keep) {
  // The earlier "Transmisja" theme became Mission Control.
  if (name === "webcast" || !THEMES[name]) name = "control";
  document.documentElement.dataset.theme = name;
  $("theme").title = t("themeTitle", THEMES[name]);
  put($("theme-name"), t("themeTitle", THEMES[name]));
  if (keep)
    try {
      localStorage.setItem("pato-theme", name);
    } catch {}
}
$("theme").onclick = () => {
  setTheme(document.documentElement.dataset.theme === "retro" ? "control" : "retro", true);
  drawView();
  if (replay) scrub();
};

/* ---------- data ---------- */
async function get(path, options) {
  const r = await fetch(path, { cache: "no-store", ...options });
  if (!r.ok) throw Error(r.status);
  return r.json();
}
async function loadHistory() {
  const req = ++historyRequest;
  const params = new URLSearchParams({
    page: String(page),
    scope: view === "history" && showReverted ? "reverted" : "career",
  });
  if (view === "history") {
    params.set("player", $("who").value);
    params.set("kind", $("kind").value);
    params.set("vessel", $("ship").value);
  }
  try {
    const hist = packet
      ? { ...packet.archives[packet.frames[tick].archive], sessions: packet.frames[tick].sessions, vessels: packet.frames[tick].vessels }
      : await get("/api/v1/events?" + params);
    if (req !== historyRequest) return;
    archive = hist;
    if (packet) {
      achData = hist.achievements || null;
      story = hist.evening || null;
    }
    const filtered = view === "history" && (showReverted || page || $("who").value || $("kind").value || $("ship").value);
    if (packet || !filtered) feed = hist.events.filter((e) => !e.reverted);
    for (const e of feed) known.set(e.id, e);
    const top = feed[0];
    if (top && lastEvent && lastEvent !== top.id && Date.now() - lastNotify > 15000) {
      lastNotify = Date.now();
      if ($("auto").checked && !(view === "broadcast" && operatorPilot)) followed = top.player_id;
      notice(() => kindName(top.type) + " · " + pname(top.player_id) + (top.vessel_name ? " · " + top.vessel_name : ""), "event " + top.player_id);
    }
    if (!filtered) {
      lastEvent = top?.id;
      detectLaunchShots(feed);
    }
    drawView();
    // A search for an edition goes on once the page it asked for is drawn.
    const want = seeking;
    if (want && view === "news") setTimeout(() => seeking === want && seekIssue(want, true));
  } catch {
    seeking = null;
    notice(() => t("chronicleUnavailable"));
  }
}
async function loadLunaFleet() {
  try {
    const snap = await get("/api/v1/fleet");
    luna = snap;
    if (view === "tracker") drawTracker();
  } catch {
    luna = null;
    if (view === "tracker") drawTracker();
  }
}
function accept(d) {
  rememberBroadcastTrails(d.players);
  nowData = d;
  lastReceive = performance.now();
  connected = true;
  if (!chosen) followed = operation()?.id || (nowData.players[followed] ? followed : PLAYERS[0]);
  if (d.problem) notice(() => (d.problem === "low_disk" ? t("lowDisk") : t("chronicleDown")));
  drawView();
}
function start() {
  if (document.hidden) return;
  if (packet) {
    accept(packet.frames[tick].live);
    loadHistory();
    return;
  }
  loadHistory();
  loadLunaFleet();
  openStream();
}
let streamRetry = null,
  streamFailures = 0;
function openStream() {
  const source = new EventSource("/api/v1/stream");
  stream = source;
  source.onmessage = (e) => {
    streamFailures = 0;
    accept(JSON.parse(e.data));
  };
  source.onerror = () => {
    connected = false;
    notice(() => t("connLost"));
    drawView();
    // The browser reconnects a dropped connection by itself. After an HTTP
    // error (a restarting server, too many viewers) it gives up for good, so
    // the page has to open the stream again.
    if (source.readyState !== EventSource.CLOSED || streamRetry) return;
    streamRetry = setTimeout(() => {
      streamRetry = null;
      if (stream !== source || document.hidden) return;
      openStream();
    }, Math.min(30000, 2000 * 2 ** streamFailures++));
  };
  source.onopen = () => notice("");
}
document.addEventListener("visibilitychange", () => {
  clearTimeout(streamRetry);
  streamRetry = null;
  stream?.close();
  stream = null;
  if (!packet) connected = false;
  if (document.hidden) {
    stopPlay();
    clearLaunch();
    remember();
  } else {
    if (lastVisibleAt !== null) since = lastVisibleAt;
    start();
  }
});
addEventListener("pagehide", () => {
  if (!document.hidden) remember();
});
addEventListener("resize", () => {
  if (replay) scrub();
});
setInterval(() => {
  if (document.hidden) return;
  if (packet) {
    tick = (tick + 1) % packet.frames.length;
    accept(packet.frames[tick].live);
    loadHistory();
  } else drawView();
}, 2000);
setInterval(() => {
  if (!packet && !document.hidden) loadHistory();
  if (["missions", "overview", "broadcast"].includes(view) && !document.hidden) loadMission();
  if ((view === "overview" || view === "broadcast") && !document.hidden) loadEvening();
  if (view === "history" && !document.hidden) loadAchievements();
}, 6000);
setInterval(() => {
  if (view === "broadcast" && nowData) loadFlightPlan(broadcastPilot());
  if (view === "tracker" && atlasTab === "map" && contractLayer && nowData)
    loadFlightPlan(contractPilot());
}, 3500);
setInterval(() => {
  if (!packet && !document.hidden && view === "tracker") loadLunaFleet();
}, 15000);
setInterval(() => {
  if (!document.hidden) remember();
}, 60000);

// The public demo opens in English. The players' own server opens in Polish.
let stored = null;
try {
  stored = localStorage.getItem("pato-lang");
  setTheme(localStorage.getItem("pato-theme"));
} catch {
  setTheme("control");
}
lang = stored === "en" || stored === "pl" ? stored : /^pl(?:-|$)/i.test(navigator.language) ? "pl" : "en";
applyStatic();
show(location.hash.slice(1) || "overview", false);
start();

setInterval(() => { if (!document.hidden && view === "tracker") { loadScience(); loadScans(); } }, 12000);
