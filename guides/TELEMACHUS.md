# Telemachus: what is read and what was verified

Tried with KSP 1.12.5 and Telemachus Reborn v1.12.0 (the mod's own `a.version` answers `1.7.0.0`) on Windows 10, on 8 and 9 December 2026.

## How the collector reads

One `GET /telemachus/datalink?alias=key&alias=key…` per reading, on `127.0.0.1` only, with a 1.5 s timeout and a 32 KiB answer limit. No WebSocket, no commands to the game. Telemachus's default `config.xml` has `PORT=8085` and `IPADDRESS=-1`; the collector requires the loopback address, so set `IPADDRESS` to `127.0.0.1`.

| PATO field | Telemachus key | Answer on the launch pad |
|---|---|---|
| game_ut, warp, met_s | t.universalTime, t.currentRate, v.missionTime | numbers |
| vessel_name, vessel_type, body, situation | v.name, v.vesselType, v.body, v.situation | text, e.g. `PRELAUNCH` |
| alt_m, ap_m, pe_m | v.altitude, o.ApA, o.PeA | metres |
| speed_m_s | v.srfSpeed | m/s |
| lat_deg, lon_deg | v.lat, v.long | degrees |
| vspeed_m_s | v.verticalSpeed | 0 |
| orbit_speed_m_s | v.orbitalVelocity | 174.96 m/s (Kerbin's rotation) |
| agl_m (computed) | v.heightFromTerrain, v.terrainHeight | 8.5 m, 72.4 m |
| time_to_ap_s, time_to_pe_s | o.timeToAp, o.timeToPe | seconds |
| stage | v.currentStage | 4 |
| throttle | f.throttle | 0 to 1 |
| mass_t | v.mass | 8.05 t |
| fuel, oxidizer, energy: amount and capacity | r.resource[X], r.resourceMax[X] | 468/468, 572/572, 210/210 |
| (gate) | p.paused | 0 in flight, 1 paused, 5 outside a flight scene |
| orbit_body, sma_m, ecc | o.referenceBody, o.sma, o.eccentricity | not yet read in the game |
| inc_deg, lan_deg, argpe_deg, true_anomaly_deg | o.inclination, o.lan, o.argumentOfPeriapsis, o.trueAnomaly | degrees, per the mod's source; not yet read in the game |
| soi_change_s | o.timeToTransition1 | seconds; 0 is dropped as "no transition ahead"; not yet read in the game |

Notes from the game:

- A resource the vessel does not carry, and any resource before the mod has built its cache, answers `-1`. The collector drops it, so a missing reading is never shown as zero.
- `r.resourceCurrent[…]` answered `-1` and `land.timeToImpact` answered the text `NaN`. PATO does not use them; time to the surface is height above terrain divided by the vertical speed.
- There is no key with the part count. A stage separation is recognised when the stage number goes down and the mass drops by more than 5 % between two readings.
- The name of a stock vessel can arrive as a localisation key (for example `#autoLOC_…`). PATO shows what the game sends.
- Every optional value is checked on its own. One bad value does not invalidate the reading.

## Verified in the running game

- All keys above answer with plausible values for a stock vessel on the launch pad.
- The collector's normal loop at 1 Hz for 30 s: no errors, median read time about 13 ms.
- The path game → collector → server → page for a vessel on the pad.

## Not verified in the game

These work in the unit tests and in the demo scene, which feed synthetic readings through the same server code, but nobody has flown them yet:

- the phase thresholds on a real ascent, orbital insertion, descent and landing;
- stage separation on a real rocket;
- `v.heightFromTerrain` over water and high above terrain;
- behaviour under time warp;
- two players in one Luna Multiplayer session, docking, switching vessels;
- the effect of the 1 Hz reads on frame rate during a heavy flight;
- the orbit keys in the table above: their units (the mod's source says degrees for the angles) and the answer of `o.timeToTransition1` with no transition ahead.

If you fly these, the readings in the event's "black box" replay are the evidence to compare with what happened in the game.
## Flight forecast in Broadcast

The optional PatoFlightPhotos add-on also exports a small flight-plan snapshot
from the game. Install the matching add-on alongside the collector, or use the
launcher that bundles both. Broadcast shows the forecast for the followed pilot.

- The Kerbin–Mun forecast uses KSP's current unpowered orbit patches. It follows
  their transitions and ends the return line at Kerbin's atmospheric boundary.
  A free return indicates that boundary will be crossed on the current course.
  Landing conditions, terrain and recovery are outside that prediction.
- After undocking or separating two command-capable craft, the console can show
  a lander and an orbiter. A docking entry requires the two vessels to merge in
  KSP. The approach uses both orbits at the same game time, over up to three
  periods of the shorter orbit or until the next orbit transition. Both craft
  must be orbiting the same body to show the approach time, range and relative
  speed.
- The game exports an updated snapshot every four seconds during flight. The
  collector uses the standard ingest key for the separate flight-plan endpoint.
  The server holds only the latest snapshot per pilot and expires it after
  14 seconds. The panel's event list follows the current KSP flight session.
