# Real-play test plan

No two-pilot session for the Alpha candidate has been recorded. Run these checks
with two actual KSP clients, both collectors running and PATO open. Use a disposable
Luna career in a test instance and leave the existing shared save outside the test.

Record the candidate SHA, versions of KSP, Luna, Telemachus, the add-on and each
collector, the UTC start time, and two test pilot aliases. Mark each row PASS,
FAIL or NOT RUN and link an event ID, redacted screenshot, replay or log excerpt.
Keep raw logs, saves and profiles private. Demo and simulated telemetry results
belong in the automation report.

Install the [PATO KSP add-on](../ksp-photos/README.md) from the candidate and
set `ksp_photo_folder` on both collectors. Enable `PATO_SHOW_DOCKING=1` in the
test instance for rows 7 and 8. For rows 14–16, record the campaign hash both
clients observed and compare it after reconnecting.

| # | Do this in the game | Expected in PATO | Answers |
|---|---|---|---|
| 1 | Sit on the pad for 30 s | No event. `PluginData/Identity.json` exists and refreshes | Add-on writes identity |
| 2 | Launch, climb past 15 m | One **launch**, with `vessel_id`, `campaign_id`, `game_mode` | Identity reaches the chronicle |
| 3 | Reach a stable Kerbin orbit | One **orbit** | Orbit rule on real numbers |
| 4 | Stage during ascent | **staging** event(s), no extra launch | Staging rule |
| 5 | Quickload, then fly on | No duplicate launch | Revert/quickload guard |
| 6 | Revert to launch (if Luna allows) | Old launch marked as reverted; new launch counts | Attempt ids + revert marker |
| 7 | Rendezvous and dock two vessels | One **docking** event; no launch or landing at the moment of docking | Docking in the chronicle; which `vessel_id` survives |
| 8 | Undock, switch to the lander, land on the Mun | One **undocking**; then a **landing** on the Mun under the lander's `vessel_id` | Undocked vessel gets its own id |
| 9 | Land gently (< 2 m/s) and hard (> 8 m/s) once each | `touchdown_m_s` filled; `hard` true only on the hard one | Touchdown speed in real play |
| 10 | Splash down in the ocean | One **splashdown** | Splashdown rule |
| 11 | Switch to another vessel already in orbit, then back | No launch or landing from switching | Vessel switch guard |
| 12 | Open the map view and the chat during a flight | Telemetry and photos continue; no extra events | Map/chat do not break readings |
| 13 | Time warp ×1000 in orbit, then back to ×1 | No events during rails warp | Warp guard |
| 14 | Both pilots fly at once in Luna, then one reconnects and flies again | Each event under the right pilot; the same `campaign_id` for both pilots and after the reconnect | Shared campaign under Luna |
| 14a | Connect one pilot to a separate Luna career on a second address or port | The second server has a different campaign and its event cannot count toward the first server's expedition | Campaign isolation |
| 15 | Start a sandbox save and launch | `game_mode` = SANDBOX, `campaign_id` different from the career | Tests vs career |
| 16 | Start a shared expedition and complete its assigned steps in separate Luna sessions | Both matching career events count, with a replay per pilot. A matching sandbox attempt or different known campaign cannot complete the goal | Shared identity, campaign binding and mission roles |
| 17 | Make an unpowered Mun encounter and escape back to Kerbin's SOI with continuous readings at ×1 | One Mun flyby on escape. A warp or vessel switch across either SOI boundary earns no stamp | Observed flyby and replay |
| 18 | Credit an experiment and run an active SCANsat pass on each PC | The Science Atlas attributes each credited result, the scan map shows distinct masks and shared coverage, and the Mission panel links to the relevant Atlas views | Real source data behind suggestions |

| 19 | Descend over level ground on an airless body and change throttle, pitch and active engines | The brake estimate uses the available vertical component. Compare it with the recorded stop. Repeat in atmosphere, where the panel uses actual thrust | Flight Assist braking estimate |
| 20 | Place a Mun return or companion-approach node, save the current course in PATO, and execute or remove the node | The preview disappears when the node is absent. The saved comparison reflects the next observed course. Changing vessel clears the old reference | Node and observed flight comparisons |
| 21 | On the Broadcast view, move the trace slider during flight and then go back to live | Cursor and selected reading stay pinned as live gauges update. Returning to live resumes the active flight trace | Independent telemetry review |

For every failed check, keep the time and the vessel name. PATO keeps the last
120 s of readings with each event, which is enough to reproduce the case in a test.
