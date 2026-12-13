# PATO LIVE — a self-hosted multiplayer telemetry dashboard for Kerbal Space Program 1

Two players each fly their own KSP 1 game with the [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1) mod. A small collector script on each player's PC reads that game's telemetry from Telemachus and sends it to one PATO server. Anyone you give a password to opens the server's page. It has six views:

- **Overview** opens with the most delicate flight in progress (a landing before an orbit insertion before an ascent), both pilots, the shared mission and the latest events. When both pilots are offline it opens with what happened since your last visit instead, with links to Missions, the Chronicle and the replays.
- **Tracking** shows the shared world as a map in four levels: the Kerbol system, a planet with its moons, the orbit at true scale (from the orbital elements in each reading; an older collector without them gives an approximate orbit, labelled so), and the surface with landing sites and the places vessels were last seen. Each body has an atlas page counted from the whole chronicle. Every marker says whether its position is live, computed, last known or schematic, and the map names the game time it is drawn for. The body textures are original procedural artwork, not terrain maps. Graphics profiles ECO, STANDARD and CINEMATIC trade detail for speed. See [the map in guides/API.md](guides/API.md#the-map).
- **Broadcast** is one flight at full size: the phase, the mission clock, a 120-second chart of the reading that matters in that phase (altitude on ascent, periapsis against the atmosphere while entering orbit, height above terrain on landing), the flight log and five instruments.
- **Missions**, **Chronicle** (confirmed events with a replayable "black box", patches and sessions) and **Newspapers** (two satirical papers, PATO Official and The Kerbin Times, written offline from confirmed events; they pick the stories worth printing, keep an archive of numbered editions and sum up each evening; see guides/PRESS.md).

The page is in Polish and English, newspapers included, with a switch in the top bar; the players' own server opens in Polish and the public demo in English. There are two themes: Mission Control (the default) and Retro. PATO only reads telemetry: it does not control the game, does not synchronise the two games with each other, and draws everything from telemetry rather than showing game video.

![Overview of the demo: one player climbing to Kerbin orbit while the other lands on the Mun](guides/live.png)

## Try the demo

[Open the live demo on GitHub Pages](https://woitush.github.io/pato-live/).

Open [`docs/index.html`](docs/index.html) in a browser (a double click on the file is enough). It is one self-contained file with two invented players and a looping two-minute scene. It needs no KSP, no account and no installation, and it makes no network requests.

The private server can use [PATO Media Packs](guides/MEDIA-PACKS.md) to illustrate newspaper editions.

## Two ways to run it

Both use the same server code, the same page and the same collector. They differ in where the server lives.

| | Permanent server | Windows launcher |
|---|---|---|
| For whom | A group with a machine that is always on (a home server, a mini PC, a VPS on a private network) | Two players with no server of their own |
| Server | `run.py` on that machine | Inside `PATO.exe` on the host player's PC, only while the host has it open |
| Chronicle | One SQLite file on the server, there whether or not anyone is playing | On the host's PC, in `%LOCALAPPDATA%\PATO Live Community` |
| Connection | Your own private network and a TLS reverse proxy ([guides/SETUP.md](guides/SETUP.md)) | A one-time invite code: over LAN/VPN directly, or over the internet through [Magic Wormhole](https://github.com/magic-wormhole/magic-wormhole) and its public relay |
| Player's PC | Python 3 and `collector/` | Nothing but the unpacked ZIP |
| Players | Two | Host and one guest |
| Source | `pato/`, `collector/`, `deploy/` | `launcher/`, built with `launcher/build.ps1` |

Pick the permanent server when you have the machine: the chronicle is the agency's history, and it is worth more when it does not depend on one player being online. Pick the launcher to try PATO with a friend in an evening.

### Windows launcher

The launcher is a prototype. It is one window that finds KSP, offers to add Telemachus Reborn v1.12.0 to `GameData` (it asks first, verifies the archive's SHA-256 and sets the mod to listen on `127.0.0.1` only), starts the server or joins the host's, runs the collector and opens the page.

- **Host:** choose "Tylko ten komputer" or a LAN/VPN address, press "Uruchom u mnie", then "Zaproś w LAN" or "Zaproś przez internet" and send the code to the other player privately. A code works once and for ten minutes.
- **Guest:** press "Dołącz do znajomego" and paste the code.
- The code carries the fingerprint of the host's self-signed certificate, so the guest's launcher talks only to that host. The passwords and tokens never appear on screen; they are stored encrypted for the current Windows account (DPAPI).
- In LAN/VPN mode the host's firewall must allow TCP 18940 on that network. The launcher does not change the firewall. Internet mode needs outbound access to the public Magic Wormhole servers on both sides.
- `PATO.exe` is not code-signed, so Windows SmartScreen warns on first start.

`launcher/START.txt` is the note shipped in the ZIP. To build the ZIP: install `launcher/requirements-build.txt` into a Python 3.13 environment, download the Telemachus v1.12.0 release archive, and run `launcher/build.ps1 -Python <python.exe> -ModZip <Telemachus zip> -BuildDir <folder> -Zip <output.zip>`. The script refuses any other Telemachus archive.

### Permanent server

The host can start the shared Mun landing mission in **Misje**. Confirmed landings
after the start count once per pilot. The live view links confirmed events for
the followed vessel to their Chronicle replays.

To add the Luna server's vessel list, set `PATO_LUNA_URL` in the server's
`.env` to its status JSON URL and restart PATO. PATO reads one shared snapshot
every 30 seconds. The collector still supplies the active flights. Keep the
Luna status URL reachable from the PATO host on your private network.

What runs where:

| Where | What | Needs |
|---|---|---|
| Server, one machine | `run.py`: the web page, the API and a SQLite file | Python 3.13 |
| Each player's PC | KSP 1 with Telemachus Reborn, and `collector/` | Windows, Python 3 (standard library only) |

The server listens on `127.0.0.1` only. The quickest first run is everything on one PC. For players on other computers, see [guides/SETUP.md](guides/SETUP.md).

**1. Start the server** (PowerShell, in the repository folder):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python ops.py init-env .env
.venv\Scripts\python run.py
```

`ops.py init-env` writes `.env` with random secrets. That file is the one place for the server's settings: the two players' names, the viewer passwords, the collector tokens, the port and the database path ([`.env.example`](.env.example) describes each line). Open <http://127.0.0.1:8790/> and sign in as `p1` with the value of `PATO_P1_VIEW` (or `p2` with `PATO_P2_VIEW`). Both cards show "Offline" until a collector connects.

To look at the same page with fictional data instead, run `.venv\Scripts\python run.py --demo`. It needs no `.env` and no password.

**2. Connect a game** (on the player's PC):

1. Install Telemachus Reborn into KSP. In `GameData/Telemachus/Plugins/PluginData/Telemachus/config.xml` set `IPADDRESS` to `127.0.0.1`. The collector refuses a Telemachus that listens on other addresses.
2. Copy `collector/config.example.json` to `collector/config.json`. Set `mod` to Telemachus's address (port `8085` unless you changed it) and `backend` to the server's address. This file is the one place for the player's settings.
3. Start KSP and go to a vessel, for example on the launch pad.
4. Run `collector\Start.cmd` (or `py -3 collector\collect.py collector\config.json`) and paste that player's token, `PATO_P1_INGEST` or `PATO_P2_INGEST`, at the hidden prompt.

**3. Check that the first sample arrived.** The collector window prints `telemetria podlaczona` ("telemetry connected"). On the page the player's card changes from "Offline" to "Online" and shows the vessel's name within two seconds. From a terminal:

```powershell
curl.exe -u p1:YOUR_P1_VIEW_SECRET http://127.0.0.1:8790/api/v1/live
```

The answer has `"state":"online"` for that player and a `sample` whose `sequence` grows. If the collector prints `oczekiwanie na lot` it is connected but the game is paused or not in a flight scene; `brak polaczenia: …` names the error and, when the server refused the reading, its status code ([troubleshooting](guides/SETUP.md#troubleshooting)).

## What was tried, and on what

- Windows 10 22H2. Server on Python 3.13.17 with the pinned packages in `requirements.txt`; collector on Python 3.15.2.
- KSP 1.12.5 with Telemachus Reborn v1.12.0, stock parts, one vessel on the launch pad: the collector read the game and the server showed it. See [guides/TELEMACHUS.md](guides/TELEMACHUS.md) for the exact fields and for what has not been tried in the game yet (real ascents and landings, Luna Multiplayer sessions, time warp).
- The flight phases, events and both newspapers are covered by the unit tests and by the demo scene, which runs through the same server code as real telemetry.
- The chronicle's rules for slow lift-offs, physics warp, planes, take-offs from other bodies, hops after a landing and a wrong PC clock are covered by unit tests with synthetic readings. None of them has been flown in the game yet.
- Known limitation: after "Revert to Launch" or a quickload the chronicle records the repeated flight's events again, for example two launches of one rocket ([guides/API.md](guides/API.md#events)). The server can mark a reverted attempt (`POST /api/v1/reverts/{attempt}`), and it accepts crash reports, science results and flight forecasts, but the collector in this repository sends only the forecast and the photos. The other senders and their KSP add-ons are not part of this repository yet.
- The launcher is a prototype. Its collector hooks are covered by a unit test; the ZIP was not rebuilt or run for this revision.
- The server has not been run on Linux. `deploy/` holds an nginx and a systemd example that were not exercised.

## More

- [Optional in-game photos](ksp-photos/README.md) at confirmed launches, orbit insertions and landings.

- [Project ideas](guides/IDEAS.md): a shared mission picker proposal and screenshots of the current portal.

- [guides/SETUP.md](guides/SETUP.md): configuration, two computers, HTTPS, backups, troubleshooting, tests.
- [guides/API.md](guides/API.md): the HTTP API, the telemetry sample and the event rules.
- [guides/TELEMACHUS.md](guides/TELEMACHUS.md): which Telemachus keys are read and what was verified in the game.
- [collector/README.md](collector/README.md): the collector on a player's PC.

## License

MIT, see [LICENSE](LICENSE). [NOTICE.md](NOTICE.md) lists the bundled illustration and the third-party software. PATO LIVE is an unofficial fan project. It is not affiliated with or endorsed by the makers of Kerbal Space Program, Telemachus or Luna Multiplayer.

## Credits & Acknowledgements

- **Woitush** — project owner and maintainer.
- **Claude (Anthropic)** — prepared the initial public release, including the English documentation and demo.
- **Codex (OpenAI)** — contributed to the portal and release tooling, documented shared missions, and implemented the Windows launcher prototype in `launcher/`.

Thanks to the maintainers of [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1)
and [Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer).
The launcher uses [Magic Wormhole](https://github.com/magic-wormhole/magic-wormhole)
for invite-code pairing and encrypted internet connections. See [UPSTREAM.md](UPSTREAM.md)
for the integration, inspiration and contribution register.
