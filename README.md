# PATO LIVE

**Your missions. Your universe. Your story.**

An open-source, self-hosted multiplayer companion for **Kerbal Space Program 1**. Fly with a friend, follow each other's missions and build a space agency with a history worth reading.

**[Open the interactive demo](https://woitush.github.io/pato-live/)** · [Quick start](#quick-start) · [Installation guide](guides/SETUP.md) · [FAQ and compatibility](guides/FAQ.md)

[![Two Kerbals in PATO Mission Control use a whiteboard to show how KSP flights become telemetry, maps, achievements and newspapers.](guides/presentation-whiteboard.webp)](https://woitush.github.io/pato-live/)

*Two players. One duck.*

The public demo follows two fictional pilots during the same evening. **Bocian is descending toward the Mun while Mewa is climbing toward Kerbin orbit.** Start in [Broadcast](https://woitush.github.io/pato-live/#broadcast), pin Bocian in Operator, and watch the instruments change during descent. Then open [the Chronicle](https://woitush.github.io/pato-live/#history) for the recorded evidence and [the newspapers](https://woitush.github.io/pato-live/#news) for what the agency made of it.

The [downloadable HTML demo](docs/index.html) runs offline without KSP or an account.

## How it works

```text
Player 1 in KSP ── Telemachus ── collector ──┐
                                            ├── Your PATO server ── Web companion
Player 2 in KSP ── Telemachus ── collector ──┘
         Luna Multiplayer runs the shared game separately.
```

Each collector reads the local game and sends telemetry to one PATO server. The server stores the agency's history in SQLite and serves a browser interface to invited viewers. Luna Multiplayer is optional for PATO and runs the multiplayer game itself. A configured Luna connection can also supply fleet information.

## Explore the agency

| Module | What you can do |
| --- | --- |
| **Mission Control** | Follow both pilots, switch instruments with the flight phase, inspect telemetry and open a full-screen Broadcast. The optional KSP add-on supplies rendezvous and Kerbin–Mun–Kerbin forecasts for the current trajectory. |
| **Universe Atlas** | Explore planets, moons, orbits and landing sites, and follow active flights and the shared fleet. |
| **Flight Chronicle & Black Box** | Revisit recorded events, replay flight readings and see a shared record of missions. |
| **Missions & Achievements** | Pick a solo Kerbin orbit or a shared Mun or Minmus expedition. See each pilot's evidence, get ideas from the Atlas and collect pilot and agency achievements. |
| **Science Atlas** | Browse recorded science and remaining opportunities by body and biome when the server has a science catalogue. Import and live attribution require their respective data sources. |
| **Flight Photography** | Capture optional in-game frames at confirmed milestones and attach them to the Chronicle and newspapers. |
| **PATO Official & The Kerbin Times** | Read the agency's version and the satirical counterpoint. Selected stories use flight history, mission results and achievements. Running stories link back to earlier editions. |

![PATO LIVE overview with two fictional pilots, an active flight and a shared mission](guides/presentation-overview.webp)

![Universe Atlas showing a fictional mission in the Kerbin system](guides/presentation-atlas.webp)

![The newspaper view showing an illustrated edition based on fictional flight data](guides/presentation-newspapers.webp)

## Quick start

**Try the app locally with sample data.** Clone the repository, then run these commands from its root on Windows:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py --demo
```

On Linux and macOS, use Python 3.13 for the server and change the virtual environment path:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py --demo
```

Open [the local demo](http://127.0.0.1:8790/). For a real game, stop demo mode and initialise your server:

```powershell
.venv\Scripts\python ops.py init-env .env
.venv\Scripts\python run.py
```

On Linux and macOS, use `.venv/bin/python` for the same two commands. Sign in as `p1` or `p2` with that player's viewer password from `.env`. Follow the [collector setup](collector/README.md) to connect each KSP installation and the [server guide](guides/SETUP.md) for private HTTPS, updates and troubleshooting. Use the same guide to enable the [optional KSP add-on](ksp-photos/README.md).

## Project status

- **Available today:** two player slots, English and Polish, a portable fictional demo, self-hosting and a persistent flight archive.
- **Early features:** flight forecasts, docking, science attribution, flyby stamps and event photography depend on their data sources and still need broader playtesting. The [real-game checklist](guides/REAL-PLAY-TESTS.md) records what to verify.
- **Windows launcher:** download the Windows x64 ZIP and its checksum from [GitHub Releases](https://github.com/woitush/pato-live/releases). Extract the entire ZIP and follow the included `START.txt`. The [launcher source](launcher/) is also available.
- **Roadmap:** more mission types, stronger science and flight identity verification, a broader range of editorial stories, and campaign retrospectives and records. See [the project ideas](guides/IDEAS.md) and [the changelog](CHANGELOG.md).

## Contributing

Open an [issue](https://github.com/woitush/pato-live/issues) for bugs or ideas. Useful flight reports include the KSP and mod versions, the expected result and a description of the flight. Redact network details, tokens and pilot profiles before attaching logs. To check a change locally, follow the [test instructions](guides/SETUP.md#tests).

## License & credits

The code is [MIT licensed](LICENSE). PATO LIVE is an unofficial, non-commercial fan project. Kerbal Space Program and its characters belong to their respective rights holders. This project is not affiliated with or endorsed by Private Division or Squad. Promotional artwork is AI-generated fan art and is not covered by the project's MIT software license.

See [NOTICE](NOTICE.md) for asset credits and [UPSTREAM](UPSTREAM.md) for the projects that make PATO LIVE possible, including [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1) and [Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer).

Woitush maintains the project. Claude contributed to the public release, documentation and editorial engine. Codex contributed to the portal, release tooling and community Windows launcher.
