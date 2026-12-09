# PATO LIVE — a self-hosted multiplayer telemetry dashboard for Kerbal Space Program 1

Two players each fly their own KSP 1 game with the [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1) mod. A small collector script on each player's PC reads that game's telemetry from Telemachus and sends it to one PATO server. Anyone you give a password to opens the server's page and watches both flights side by side: the flight phase, the mission clock, the readings that matter in that phase (climb rate and stage on ascent, periapsis while entering orbit, height above terrain and vertical speed on landing), fuel and throttle bars, a position map, a chronicle of confirmed events with a replayable "black box", and a satirical two-newspaper page written from those events.

The interface and the newspapers are in Polish. PATO only reads telemetry: it does not control the game and does not synchronise the two games with each other.

![Live view of the demo: one player entering Kerbin orbit while the other lands on the Mun](guides/live.png)

## Try the demo

[Open the live demo on GitHub Pages](https://woitush.github.io/pato-live/).

Open [`docs/index.html`](docs/index.html) in a browser (a double click on the file is enough). It is one self-contained file with two invented players and a looping two-minute scene. It needs no KSP, no account and no installation, and it makes no network requests.

## Run it yourself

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

The answer has `"state":"online"` for that player and a `sample` whose `sequence` grows. If the collector prints `oczekiwanie na lot` it is connected but the game is paused or not in a flight scene; `brak polaczenia: …` names the error ([troubleshooting](guides/SETUP.md#troubleshooting)).

## What was tried, and on what

- Windows 10 22H2. Server on Python 3.13.17 with the pinned packages in `requirements.txt`; collector on Python 3.15.2.
- KSP 1.12.5 with Telemachus Reborn v1.12.0, stock parts, one vessel on the launch pad: the collector read the game and the server showed it. See [guides/TELEMACHUS.md](guides/TELEMACHUS.md) for the exact fields and for what has not been tried in the game yet (real ascents and landings, Luna Multiplayer sessions, time warp).
- The flight phases, events and both newspapers are covered by the unit tests and by the demo scene, which runs through the same server code as real telemetry.
- The server has not been run on Linux. `deploy/` holds an nginx and a systemd example that were not exercised.

## More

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
- **Codex (OpenAI)** — contributed to the portal and release tooling, documented shared missions, and implemented a separate Windows launcher prototype.

Thanks to the maintainers of [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1)
and [Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer).
The launcher uses [Magic Wormhole](https://github.com/magic-wormhole/magic-wormhole)
for invite-code pairing and encrypted internet connections. See [UPSTREAM.md](UPSTREAM.md)
for the integration, inspiration and contribution register.
