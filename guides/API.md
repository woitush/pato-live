# API v1

One process listens on `127.0.0.1:8790`. Viewers use HTTP Basic with the user name `p1` or `p2`; collectors use a Bearer token that the server maps to a player. `openapi.json` is a copy of the schema the running server returns at `/api/v1/schema`.

| Method and path | Access and result |
|---|---|
| GET /healthz | Liveness and version. |
| GET /readyz | 200 when the database is available and the disk reserve is kept, 503 otherwise. |
| GET /api/v1/schema | Viewer. OpenAPI 3.1 of the running build. |
| POST /api/v1/ingest | Collector token, JSON up to 4096 bytes. 200 with `archived` and `interval_s`. |
| GET /api/v1/live | Viewer. `players` with an entry per player: `state, age_s, sample, resources, flight, trace`; plus `source` and `problem`. |
| GET /api/v1/stream | Viewer. Server-sent events, the same JSON as `live` every 2 s. At most 8 open streams, the ninth gets 429. |
| GET /api/v1/events | Viewer. `page` from 0, 50 events a page, newest first. Filters `player`, `kind`, `vessel` (part of the name). Returns events, sessions, vessels, records, totals, articles. |
| GET /api/v1/events/{id}/replay | Viewer. The readings of the stretch that ended with the event, up to 120 s. |
| POST /api/v1/events/{id}/reaction | Viewer. JSON such as `{"emoji":"👏"}` and the header `X-Pato-Intent: react`. One reaction per viewer per event. Read-only in demo mode. |
| GET /api/v1/fleet | Viewer. The last Luna snapshot, read every 30 s when `PATO_LUNA_URL` is set: `status` (disabled, connecting, online, stale, offline), `observed_at`, `vessels`, `truncated`, `subspaces`. See [Luna fleet](#luna-fleet). |

Errors: 401 without valid credentials, 409 for a duplicate, an old sequence number, or a finished session, 413 over the size limit, 422 for unknown or invalid fields, 429 above five accepted readings in 2 s per token.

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
| orbit_body | the body the orbit is around, as the game names it |
| sma_m, ecc | semi-major axis in metres (negative on an escape trajectory), eccentricity |
| inc_deg, lan_deg, argpe_deg | inclination, longitude of the ascending node, argument of periapsis, degrees |
| true_anomaly_deg | position on the orbit at `game_ut`, degrees from periapsis |
| soi_change_s | seconds of game time to the next change of sphere of influence; absent when none is ahead |

The orbit fields come from the same request to the game as the rest of the reading. The map propagates the orbit from `game_ut` with Kepler's equation and draws the result as computed, never as observed: a burn, a manoeuvre or a change of sphere of influence makes it wrong until the next reading.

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

`trace` holds `observed_at_utc, game_ut, alt_m, agl_m, vspeed_m_s, pe_m` for the last 120 s.

## Events

An event needs the same vessel, body and session, continuous game time, no rails warp (physics warp up to 4× counts as flight), readings at most 6 s apart with consecutive sequence numbers, one reading of the earlier state and two of the new one. A kerbal on EVA and a flag write no events.

| Type | Condition |
|---|---|
| launch | From `PRELAUNCH`, `LANDED` or `SPLASHED` into flight on any body, once the vessel is 15 m above where it rested. A slow rocket is recorded when it gets there; a hop that stays lower is not a launch. |
| landing | From flight to `LANDED`, two readings. One per flight: after a landing the next one needs a launch first, so bounces and small hops add nothing. |
| splashdown | FLYING or SUB_ORBITAL → SPLASHED. |
| orbit | FLYING, SUB_ORBITAL or ESCAPING → ORBITING, two readings. At Kerbin only with `PATO_STOCK_KERBIN=1` and periapsis above 70 000 m; at any other body with periapsis above the surface. |
| staging | In flight, the stage number went down and the mass dropped by more than 5 % between two consecutive readings. Needs `stage` and `mass_t`. Igniting the next engine without dropping anything is only a `stage` note. |

An event carries its id, type, vessel, body, UTC and game time, `lat_deg` and `lon_deg` from the reading that completed it (absent in events recorded before they were kept), `evidence_refs` (the three readings that prove it), and, where measured, `stage` or `touchdown_m_s`. The first event of a type gives the player the matching achievement. Each event except `staging` gets two newspaper articles built from templates; `facts` are kept apart from the `satire`. `satire` and `paragraphs` are in Polish; `en` holds the same column in English (`satire`, `paragraphs`). The field is optional, so a client that ignores it keeps working. There are no rules for crashes, docking or resource transfer.

Known limitation: the chronicle does not know about reverts. After "Revert to Launch" or a quickload the same flight is flown again, so the chronicle shows a second `launch` (and a second `landing`, `orbit` and so on) for it, and a landing that was later reverted still counts for a shared mission.

## Luna fleet

Each vessel has `id`, `name`, `type`, `situation`, `lat`, `lon`, `alt`, `referencebody` (Luna's body index, a number) and `orbit`. `orbit` holds `sma_m`, `ecc`, `inc_deg`, `lan_deg`, `argpe_deg`, `mean_anomaly_rad` (at the epoch) and `epoch_ut` (seconds of game time), or is `null` when the server does not report them (Luna before 0.28). `subspaces` lists `id` and `time_s`, the game time of each Luna subspace as the server reports it; players in different subspaces see different moments of the same world, so the map never shows their positions as simultaneous. These fields follow Luna's source code and have not been checked against a running server yet.

## Storage

A new database runs the migrations in `pato/migrations/` in order. An unknown newer schema stops the start. While SQLite is failing the server keeps the live view in memory, answers `archived: false` and reports 503 on `/readyz`. Periodic readings expire after 30 days; events stay.
