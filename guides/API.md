# API v1

One process listens on `127.0.0.1:8790`. Viewers use HTTP Basic with the user name `p1` or `p2`; collectors use a Bearer token that the server maps to a player. `openapi.json` is a copy of the schema the running server returns at `/api/v1/schema`.

| Method and path | Access and result |
|---|---|
| GET /healthz | Liveness and version. |
| GET /readyz | 200 when the database is available and the disk reserve is kept, 503 otherwise. |
| GET /api/v1/schema | Viewer. OpenAPI 3.1 of the running build. |
| POST /api/v1/ingest | Collector token, JSON up to 4096 bytes. 200 with `archived` and `interval_s`. |
| POST /api/v1/crashes | Collector token. Report confirmed destruction from the local KSP/Luna log. Final matching telemetry is retained for replay and analysis. Returns 204 and `X-Pato-Event-Id` when photos are enabled. |
| POST /api/v1/reverts/{attempt} | Collector token. Report a confirmed revert for that pilot's attempt UUID. Returns 204. |
| POST /api/v1/flight-plan | Collector token, JSON up to 64 KiB, at most one every 2 s. The KSP add-on's forecast for the flown vessel: the lander and orbiter pair, their closest approach, and the Kerbin–Mun–Kerbin route with its outcome (`free_return`, `miss`, `mun_impact`, `mun_orbit` or `unknown`) and, on a return leg, `return_pe_m`. An updated add-on can supply optional `braking` and `maneuver` snapshots. Returns 204. Kept in memory only. |
| GET /api/v1/flight-plan | Viewer. `player` is `p1` or `p2`. The latest plan, or `null` once it is older than 14 s. |
| GET /api/v1/live | Viewer. `players` with an entry per player: `state, age_s, sample, resources, flight, trace`; plus `source` and `problem`. |
| GET /api/v1/stream | Viewer. Server-sent events, the same JSON as `live` every 2 s. At most 8 open streams, the ninth gets 429. |
| GET /api/v1/science | Viewer. Select a planet or moon with `body`. Returns known science subjects, catalogue opportunities and recent credited results by pilot. |
| POST /api/v1/science | Collector. Idempotent report of locally credited science. The token determines the pilot. |
| PUT /api/v1/science/catalog | Collector. Upload the game's science experiment and biome catalogue. Up to 64 KiB. |
| GET /api/v1/mission | Viewer. Returns the active or last expedition, catalogue, recent completed expeditions and Atlas suggestions. |
| POST /api/v1/mission | Viewer with `X-Pato-Intent: mission`. The host can start shared goals. Either viewer can start the solo goal. |
| POST /api/v1/mission/abandon | Owner or host with `X-Pato-Intent: mission`. Body contains the expected mission `id`. |
| GET /api/v1/scans | Viewer. Select the body using the optional query parameter. Returns the body list and the coverage saved for each pilot. |
| PUT /api/v1/scans | Collector. Accepts one body and its fixed-size coverage mask, up to 64 KiB. Coverage is merged with the pilot's previous mask, so retries and late uploads cannot erase cells. |
| GET /api/v1/events | Viewer. `page` from 0, 50 events a page, newest first. Filters `player`, `kind`, `vessel` (part of the name), and `scope` (`all`, `career`, or `reverted`). Returns events, sessions, vessels, records, totals, articles, the 20 latest evening summaries, and atlas summaries `bodies` and `places`. |
| GET /api/v1/press/summaries | Viewer. Evening summaries, newest first. `before` (edition number) and `limit` (1–50, default 20) page through older ones. |
| GET /api/v1/press/media/{id}/{digest} | Viewer. Local editorial artwork referenced by a published article, or 404 when missing or changed. |
| GET /api/v1/evening | Viewer. The newest run of play without a break of two hours: up to five `moments` (one per flight, with its event, badges and newspaper issue), the course of each flight in `flights`, `tally`, `badges`, `softest` splashdown when both pilots have a measured one, and `reverted` attempts, which count for nothing else. |
| GET /api/v1/events/{id}/replay | Viewer. The readings of the stretch that ended with the event, up to 120 s. |
| PUT /api/v1/events/{id}/photo | Owner's collector token. Recent launch, orbit, landing, splashdown or confirmed crash only. JPEG up to 300,000 bytes. Returns 204. Enabled by `PATO_PHOTO_DIR`. |
| GET /api/v1/events/{id}/photo | Viewer. The private JPEG, or 404 if missing or evicted. |
| POST /api/v1/events/{id}/reaction | Viewer. JSON such as `{"emoji":"👏"}` and the header `X-Pato-Intent: react`. One reaction per viewer per event. Read-only in demo mode. |

Errors: 401 without valid credentials, 409 for a duplicate, an old sequence number, or a finished session, 413 over the size limit, 422 for unknown or invalid fields, 429 above five accepted readings in 2 s per token.

An ingest receipt includes `photo_event_id` for newly recorded events eligible
for a photo when capture is enabled on the server. An event in the Chronicle
includes `has_photo` when a stored frame can be fetched.

## Telemetry sample

Required: `schema_version: 1`, `session_id` (a UUID the collector makes at start), `sequence` (an integer rising from 1), `observed_at_utc` with an offset, `quality` (`flight` or `idle`). The server keeps its own time: when the first timestamp of a session is more than 20 s behind or 3 s ahead of the server clock, the server shifts every timestamp of that session by the difference, and `observed_at_utc` in its answers is the shifted value. Everything else is optional; a missing field or `null` means "no reading", while zero is a reading. `fixtures/sample.json` is a minimal example.

| Field | Unit |
|---|---|
| game_ut, met_s | seconds of game time, seconds since launch |
| warp | time-warp multiplier |
| vessel_name, vessel_type, body, situation | text from the game |
| alt_m, ap_m, pe_m | metres above the body's reference level, may be negative |
| agl_m | metres above local terrain; over water, above the sea surface |
| speed_m_s, orbit_speed_m_s | m/s, surface and orbital |
| vspeed_m_s | m/s, positive upwards |
| time_to_ap_s, time_to_pe_s | seconds of game time |
| lat_deg, lon_deg | degrees, longitude normalised to [−180, 180) |
| stage, throttle, mass_t | integer, 0 to 1, tonnes |
| fuel_u, ox_u, energy_u | units of LiquidFuel, Oxidizer, ElectricCharge |
| fuel_max_u, ox_max_u, energy_max_u | capacity of the same resource |

Optional flight conditions in each sample are `external_temp_k`, `hot_part_temp_k`,
`hot_part_ratio` (fraction of the thermal limit), `g_load`, `mach` and
`dynamic_pressure_kpa`. The website displays temperatures in Celsius.
Collectors omit unsupported readings.

## Resources and flight phase in `live`

`resources` gives `*_u`, `*_max_u` and `*_pct` for fuel, oxidizer and energy. The percentage is amount divided by capacity from the same reading: `null` without a capacity, 0 for an empty tank. A resource reading is valid for 15 s and only for the same vessel and session.

`flight` is computed by the server for each player from the vessel's situation and successive readings:

| Field | Meaning |
|---|---|
| phase | idle, pad, ascent, coast, insertion, orbit, landing, touchdown, surface |
| since_ut | game time at which the phase began |
| vspeed_m_s | the game's vertical speed, or the difference of two heights at most 10 s of game time apart |
| pe_rate_m_s | rate of change of periapsis over the last 10 s of game time |
| touchdown | after contact: `kind` (landed or splashed), `body`, `game_ut` and `speed_m_s`, the last descent speed measured at most 3.5 s of game time before contact, otherwise null |
| notes | up to six recent flight messages with game time: liftoff, stage, separation, orbit, deorbit, approach, contact, splash, soi |

Rules. `PRELAUNCH` is `pad`; `LANDED` and `SPLASHED` are `touchdown` after an observed contact and `surface` otherwise. A landing begins when an airborne vessel descends faster than 1 m/s and is below 30 km above terrain or less than 180 s from it at the current rate, so the descending half of an orbit does not count. `insertion` is suborbital flight with periapsis rising faster than 20 m/s; after the game reports `ORBITING` it lasts while the engine burns or periapsis changes faster than 5 m/s. Phases the game itself reports take effect at once. The others must hold for three consecutive readings, and leaving a landing or an insertion for five, so a reading at a boundary does not flip the view. A change of vessel or a mission clock running backwards resets the state. A gap longer than 15 s or game time going backwards clears the history: after the signal returns the phase follows the current reading and no contact is invented. Rates use game time, so time warp does not inflate them. A change of body clears the height and periapsis history.

`trace` holds time, altitude, speed and periapsis for up to 120 s of the active flight, with breaks marked when readings are disconnected. Stage, throttle and hottest-part telemetry are included when the collector reports them. The viewer can freeze a copy of the trace while the live instruments continue.

## Events

An event needs the same vessel, body and session, continuous game time, no rails warp (physics warp up to 4× counts as flight), readings at most 6 s apart with consecutive sequence numbers, one reading of the earlier state and two of the new one. A kerbal on EVA and a flag write no events.

| Type | Condition |
|---|---|
| launch | From `PRELAUNCH`, `LANDED` or `SPLASHED` into flight on any body, once the vessel is 15 m above where it rested. A slow rocket is recorded when it gets there; a hop that stays lower is not a launch. |
| landing | From flight to `LANDED`, two readings. One per flight: after a landing the next one needs a launch first, so bounces and small hops add nothing. |
| splashdown | FLYING or SUB_ORBITAL → SPLASHED. |
| orbit | FLYING, SUB_ORBITAL or ESCAPING → ORBITING, two readings. At Kerbin only with `PATO_STOCK_KERBIN=1` and periapsis above 70 000 m; at any other body with periapsis above the surface. |
| staging | In flight, the stage number went down and the mass dropped by more than 5 % between two consecutive readings. Needs `stage` and `mass_t`. Igniting the next engine without dropping anything is only a `stage` note. |

An event carries its id, type, vessel, body, UTC and game time, `lat_deg` and `lon_deg` when available, `evidence_refs` (the three readings that prove it), and, where measured, `stage` or `touchdown_m_s`. The first event of a type gives the player the matching achievement. The press writes about launches, orbits, landings and splashdowns; `facts` are kept apart from the `satire`. `satire` and `paragraphs` are in Polish; `en` holds the English column (`satire`, `paragraphs`): the same facts and the same number of paragraphs, but its own jokes. guides/PRESS.md describes how the columns are written.

Each article is written once, when its event is recorded, and stored in the `editions` table. A later library never changes it. If writing fails, the event is kept and its edition is written after the next start of the server, once. The optional fields, which a client may ignore:

| Field | Meaning |
|---|---|
| `issue` | Edition number, shared by both papers' columns about one event. |
| `tier` | `brief` (headline and one paragraph, one paper only), `news`, `feature` (with a quote), `special` (with a notice), `summary`. The paper selects: every event gets a news value, and routine or repeated events, or any beyond a budget of two news or briefs an hour, are folded into the evening summary and get no article. Firsts on record, records and shared successes always run (guides/PRESS.md, Editorial policy). |
| `category` | Such as `launch_repeat`, `orbit_first`, `landing_hard`, `summary`. |
| `format` | `article` for now. `breaking`, `investigation`, `press_conference`, `report`, `notice`, `ad`, `interview`, `flashback` and `agency_review` are reserved. |
| `blocks` | The paragraphs again, in the same order and text, each with its `role`: `lead`, `body`, `quote`, `memory`, `punch`. A `quote` has a `speaker`: a fictional spokesperson of a fictional institution, never a player. |
| `extras` | Notices and advertisements, `{format, title, text}`. Fiction, plain text. An advertisement may carry `media_id` and `media_digest` of its illustration. |
| `refs` | Numbers of earlier editions the text points to ("see no. 12"). |
| `media_id`, `media_digest` | Optional permanent pack asset ID and SHA-256 at publication. The browser falls back to bundled artwork when the file is unavailable. |
| `media_more` | Further illustrations of a feature, special or summary, `[{media_id, media_digest}]`. |
| `media_lead` | `photo` when the column leads with the authentic in-game frame of its event, `illustration` when it leads with its picture. Missing in editions printed before 2026-12-13. |
| `library`, `status` | Version of the fragment library; `generated`, `fallback` (only safe texts fitted) or `legacy` (written before the archive existed). |

An evening summary has `event_id` null, `tier` `summary` and `facts` `{id, type: "summary", start, end, counts, players}`. It is written once both collectors have sent nothing for 10 minutes, covers at most the last 12 hours, and needs at least 3 events. Summaries come only in the `summaries` list of `GET /api/v1/events` and from `GET /api/v1/press/summaries`, never in `articles`. The Kerbin Times' summary opens its `extras` with a factual `notice` titled "Z kroniki wieczoru" / "Also in the Chronicle" that counts the folded events. Deorbits, docking, running out of fuel and rescues have texts ready but are not published: the collector does not detect them reliably yet. Dockings and undockings that the add-on's forecast reports are recorded as `docking` and `undocking` events, but `GET /api/v1/events` leaves them out of every list until the operator sets `PATO_SHOW_DOCKING=1`.

Revert-aware clients include an optional `attempt_id` UUID in flight samples and POST `/api/v1/reverts/{attempt}` with the collector token when Luna confirms a revert. The route is idempotent and only affects that collector's pilot. Confirmed events and replays remain visible in the reverted archive with `reverted: true` and do not count for missions, achievement totals or the atlas. Older clients and events keep their existing behavior. Quickload and loss of signal do not report a revert. Scoped pages report `reverted_count` (distinct pilot attempts matching the filters) and `has_more`. The paper omits reverted editions and hides previously issued summaries whose counts were invalidated by a later revert.

Every page of `/api/v1/events` also carries two summaries of the attempts that were kept, whatever the filters, for the map's atlas pages: `bodies`, one row per body and event type with `n`, `first_ts` (Unix seconds of the first one), `first_player` and `first_vessel`; and `places`, the 100 most recent landings and splashdowns that have `lat_deg` and `lon_deg`, with `id`, `player_id`, `type`, `body`, `vessel_name` and `real_timestamp`.

## Luna fleet

Each vessel has `id`, `name`, `type`, `situation`, `lat`, `lon`, `alt`, `referencebody` (Luna's body index, a number) and `orbit`. `orbit` holds `sma_m`, `ecc`, `inc_deg`, `lan_deg`, `argpe_deg`, `mean_anomaly_rad` (at the epoch) and `epoch_ut` (seconds of game time), or is `null` when the server does not report them (Luna before 0.28). `subspaces` lists `id` and `time_s`, the game time of each Luna subspace as the server reports it; players in different subspaces see different moments of the same world, so the map never shows their positions as simultaneous. These fields follow Luna's source code and have not been checked against a running server yet.

## The map

The Tracking view draws its map from what the page already has: the live stream, `/api/v1/events` and `/api/v1/fleet`. It sends no request of its own and draws a frame only when something changes. The code is in `pato/web/atlas/`: `catalog.js` (the stock system; a modded system would be another entry, and is not supported until tested), `kepler.js` (orbits), `textures.js` (the procedural textures), `map.js` (drawing and input). Every marker says what kind of position it is: live (the reading itself), computed (propagated from the orbit in an earlier reading or in Luna's snapshot), last known, or schematic (placed by longitude only). Bodies are placed for the followed player's game time; another player's or another Luna subspace's time is named on the map, not hidden. A browser without a 2D canvas gets the earlier SVG map.

The textures are original procedural artwork, not surface maps, and the map says so. `tools/bake_textures.py` bakes them into `pato/web/atlas/tex/` (WebP at 128, 256, 512 and 1024 px, listed with sizes and hashes in `manifest.json`); without those files the page works them out itself. The public demo file does that, to stay one file.

## Storage

A new database runs the migrations in `pato/migrations/` in order. An unknown newer schema stops the start. While SQLite is failing the server keeps the live view in memory, answers `archived: false` and reports 503 on `/readyz`. Periodic readings expire after 30 days; events stay.

## Expeditions and pilot passport

The catalogue currently includes `kerbin-orbit`, `minmus-expedition` and
`mun-landing`. Only one expedition is active for this two-player agency.
The Kerbin orbit belongs to the viewer who starts it and requires stock Kerbin
orbit events to be enabled. Minmus requires an orbit
by P1 and a landing by P2. The Mun goal requires a landing from both pilots.
Steps can be completed in separate sessions. A start can carry a client-generated
`request_id` UUID to make a retry safe even after completion. Abandoning an
expedition requires its current ID so a stale tab cannot cancel the next one.

New expeditions count only matching flight events after their start, with
`game_mode=CAREER` and a valid campaign hash from the identity add-on. Under
Luna Multiplayer pilots connected to the same IP address and port in career
mode send the same hash, including after reconnecting. Different endpoints
or game modes have separate identities. An operator may set `PATO_MISSION_CAMPAIGN` to a confirmed common hash. Otherwise
the first matching career event fixes the campaign, including if that attempt
is later reverted. Open legacy expeditions accept older entries without
identity, but exclude explicit sandbox modes and conflicting known campaigns.
A confirmed revert removes the affected evidence from progress. The Chronicle
retains replays. A new Mun or Minmus finale is omitted from the paper if one
of its supporting entries is subsequently reverted.

The board suggests a Science Atlas experiment and a layer on Mun's shared
SCANsat map. Experiment availability depends on researched parts and in-flight
equipment. Scan coverage measures grid cells. A missing mask has unknown
coverage. Suggestions are planning shortcuts; this release has no automatic
science or scan mission credit.

The Chronicle's `passport` groups visits by pilot, body and category.
`verified` distinguishes identified career entries from older telemetry.
Explicit sandbox and reverted entries are excluded from the passport.
A flyby needs a continuously observed entry and escape back to the previous
sphere of influence by the same vessel and attempt, with advancing game time.
A trajectory prediction, vessel switch, sample gap or rails warp cannot provide
the evidence. Unsupported or missed encounters remain unrecorded.
Validate the common Luna identity and real flight cases in
[the flight checklist](REAL-PLAY-TESTS.md) before relying on them.

## Science Atlas

Import an existing Luna ResearchAndDevelopment snapshot with
`python tools/import_science.py PATH_TO_PATO_DB PATH_TO_LUNA_SNAPSHOT --catalog PATH_TO_KSP_CATALOG`.
The optional catalogue supplies stock experiment and biome combinations. A blank
result means the shared snapshot has no credited result for that combination.
It can require unlocked technology or a particular instrument. Imported progress
has no pilot attribution unless `PATO_SCIENCE_SEED_PLAYER` names its sole pilot
(`p1` or `p2`). Attributed imported points appear beside the recorded ranking.
Credited results reported by the launcher are attributed
to its pilot and kept separately. Recorded awards linked to a confirmed reverted
attempt are excluded from the ranking and the visible research totals.

An optional `PATO_LUNA_SNAPSHOT` path points to an inventory exported by
`tools/luna_world_snapshot.py PATH_TO_LUNA_VESSELS`. Run the exporter on a
read-only view of Luna's save and refresh the file atomically. PATO stops
displaying its orbital inventory when the snapshot is over 150 seconds old.
The map can infer the last observed pilot from a vessel ID or an unambiguous
matching name and body. Luna's saved vessel list does not contain ownership.

## Scan coverage

The mask is base64 for 24,300 bytes. It contains three consecutive 8,100-byte
bitmaps (biomes, elevation, optical imagery), each 360 columns by 180 rows. The
first row is the southernmost, the first column starts at -180 degrees, and bits
within a byte are least significant first. An update carries one body. The
collector's token supplies pilot identity. The browser combines masks with a
union for total coverage and an intersection for overlapping cells.

The KSP bridge observes SCANsat 22.3 during an active scan pass in a Luna session.
Pre-existing data from the save, background vessels and spectating are excluded
from pilot attribution. The bridge writes only its bounded local coverage
files, one folder per campaign, starting empty on every Luna connection. The
collector uploads only recent files from the folder named by the observed
campaign and ignores files from earlier runs. The API writes only PATO's
SQLite database and merges the received scans into the agency map. Schema
migration 008 creates the coverage table. To contribute scans, update the
add-on and collector. Older clients can continue sending telemetry.
