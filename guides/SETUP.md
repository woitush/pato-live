# Setup

## What to install

- On the server, use Python 3.13 and the packages pinned in `requirements.txt`.
- Each pilot uses KSP 1 and Telemachus Reborn with the collector. Set the mod's
  `IPADDRESS` to `127.0.0.1` in
  `GameData/Telemachus/Plugins/PluginData/Telemachus/config.xml`.
- Luna Multiplayer runs the shared game on its own. If you also want the Luna
  fleet in PATO, set `PATO_LUNA_URL` to the reachable status URL on the server.
- For vessel identity, photographs and orbital forecasts, build and install
  the [optional KSP add-on](../ksp-photos/README.md) and set
  `ksp_photo_folder` in the collector's configuration.

## The two configuration files

**Server: `.env`** in the repository folder. `run.py` reads it at start; real environment variables take precedence. Create it with `python ops.py init-env .env` (random secrets) or copy `.env.example` and fill it in.

| Key | Meaning |
|---|---|
| `PATO_P1_NAME`, `PATO_P2_NAME` | Names shown for the blue and the amber player, up to 24 characters. |
| `PATO_P1_VIEW`, `PATO_P2_VIEW` | Passwords for the page. The user name is `p1` or `p2`. |
| `PATO_P1_INGEST`, `PATO_P2_INGEST` | Tokens of the two collectors. The token decides which player a reading belongs to. |
| `PATO_PORT` | Port on `127.0.0.1`, 8790 by default. `run.py --port` overrides it. |
| `PATO_DB` | SQLite file, `pato.db` by default. |
| `PATO_STOCK_KERBIN` | `1` counts an orbit of Kerbin when periapsis stays above 70 km. `0` turns orbit events off at Kerbin, for games where Kerbin is not stock. Orbits of other bodies are recorded either way. |
| `PATO_SHOW_DOCKING` | `1` shows dockings and undockings in the Chronicle and the API. They are always recorded, but stay hidden until real play confirms the detection (guides/REAL-PLAY-TESTS.md, rows 7 and 8). |
| `PATO_MISSION_CAMPAIGN` | Optional 16-character career hash reported by the identity add-on. Use a confirmed hash common to both pilots. Without a configured hash, each new expedition follows its first qualifying career event. |

The four secrets must be different ASCII strings of at least 32 characters, or the server does not start. `python ops.py rotate .env PATO_P1_VIEW` replaces one of them; restart the server afterwards.

The internal identifiers `p1` and `p2` are fixed: they are the sign-in names, the keys in the API and the two colours. There are exactly two player slots.

**Player's PC: `collector/config.json`**, copied from `collector/config.example.json`: the address of Telemachus and the address of the server. See [collector/README.md](../collector/README.md).

## Players on other computers

The server binds to `127.0.0.1` and speaks plain HTTP. The collector sends its token only to an `https://` address, or to `http://127.0.0.1` on the same PC. So for a second computer you need something in front of the server that terminates TLS with a certificate the players' PCs trust, on a network both can reach (a LAN, a VPN, or the internet if you accept that exposure):

- `deploy/nginx.conf.example` is a reverse-proxy block for this. Replace the upper-case placeholders. Server-sent events need `proxy_buffering off`, which the example sets.
- `deploy/pato.service` is a systemd unit for the server.

Both files are examples that were written for this project but never run on a real host. Treat them as a starting point.

The page is protected by HTTP Basic passwords and the API accepts at most 4096 bytes per request and five readings per two seconds per token. There is no other hardening; do not put the server on the open internet without the proxy.

## Clocks

The server's clock decides when a reading happened. If a player's PC clock differs from it by more than 20 s behind or 3 s ahead, the server shifts that collector's timestamps by the difference for the rest of the session, so a wrong PC clock costs nothing. Only the server's own clock has to be right for the dates in the chronicle.

## Backups

```powershell
.venv\Scripts\python ops.py backup pato.db backups\pato-copy.db
```

makes a consistent copy of the database while the server runs and checks its integrity. `ops.py restore <copy> <new file>` does the same in the other direction; point `PATO_DB` at the new file.

## Updating

Back up SQLite and keep a copy of the current application revision. Back up
any photo and media directories separately. Stop PATO, update the source
and install the pinned requirements, then restart the server so it runs the
database migrations. Update the collectors and optional KSP add-on after
the server is ready. Check `/readyz` and open the Chronicle before starting
another session. To roll back a release that migrated the database, use your
old revision together with the copy made before the migration.

## Troubleshooting

| Symptom | Cause |
|---|---|
| Server exits with "must be four different ASCII secrets" | `.env` is missing or still has placeholders. Run `python ops.py init-env .env`. |
| The page asks for a password again and again | User name must be `p1` or `p2`, the password the matching `PATO_…_VIEW` value. |
| Collector: `brak polaczenia: CalledProcessError` | The Telemachus port is not open, is not owned by `KSP_x64`, or listens on more than the loopback address. Set `IPADDRESS` to `127.0.0.1` in Telemachus's `config.xml`, check the port in `config.json`, start the game first. |
| Collector exits at once with a line about the address (`Adres serwera…` or `Adres moda…`) | `backend` is not `https://…` and not `http://127.0.0.1:PORT`, or `mod` is not `http://127.0.0.1:PORT`. |
| Collector: `brak polaczenia: HTTPError 401` (or 409, 429) | The number is the server's answer: 401 wrong token, 409 a second collector running with the same token, 429 too many requests. |
| Collector: `brak polaczenia: URLError` | The server is not reachable at `backend`. |
| Card says "Nieaktualne" or "Offline" | No reading for 15 s or 45 s. The collector stopped or lost the connection. |
| No "orbit" event at Kerbin | `PATO_STOCK_KERBIN` is not `1`, or periapsis is below 70 km. |
| No fuel percentage | The vessel has none of that resource, or the collector is older than the server and sends no capacities. |

## Tests

For a first Windows acceptance run, start from a clean x64 Windows user with
stock KSP 1.12.5 and no imported PATO profile. Check the ZIP hash, extract the
whole archive to a writable folder and follow its `START.txt`. Confirm that
the launcher opens its setup wizard, finds KSP or accepts its folder, prompts
before installing Telemachus, opens the portal and receives a reading from a
powered antenna. Check closing, reopening (straight to the Play screen) and an
invitation to a second test computer. `tests/test_launcher.py` covers the
launcher's rules and, on Windows with the launcher requirements, a host and a
guest session on one PC. Record
the ZIP SHA-256, Windows build, KSP version and evidence for each step. A
launcher process test without KSP covers only the packaged runtime.

```powershell
.venv\Scripts\python -m pip install -r requirements-test.txt
.venv\Scripts\python -m unittest discover -s tests
.venv\Scripts\python tools\export_demo.py docs\index.html
.venv\Scripts\python tests\browser.py docs\index.html
```

The unit tests need nothing but the packages. `tools/export_demo.py` rebuilds the demo file from the sources. `tests/browser.py` drives the demo and a real local server in Microsoft Edge through Playwright, at desktop and phone width, and fails on any network request made by the demo file. For bundled Chromium use `python -m playwright install chromium` and run the test with `--channel chromium`.

Check the version with `python run.py --version` and `python collector/collect.py --version`. The launcher shows it in the window and includes `PATO-VERSION.txt` in the ZIP. The add-on exposes it as its product version. Inspect `pato-version` in the demo's HTML metadata.

Two more scripts need a Windows PC and OpenSSL (the one shipped with Git for Windows works): `tests/load.py --seconds 65` measures the server under two simulated collectors and four viewers, and `tests/pc_loop.py --mod http://127.0.0.1:8085` runs the real collector against a running KSP and a temporary HTTPS server and checks that eight consecutive readings arrive.

## GitHub Pages

`docs/` contains only the demo (`index.html`, one self-contained file) and an empty `.nojekyll`. In the repository settings choose Pages, "Deploy from a branch", branch `main`, folder `/docs`. The file has no absolute paths, so it works under `https://<user>.github.io/<repository>/`.


### Private launcher update channel

A deployment can supply a private update feed in a `launcher-updates` directory
beside its configured SQLite database. The portal serves `manifest.json` and
the SHA-256-named executable only to authenticated pilot accounts. The demo
does not serve update files.

The private launcher must embed the channel's Ed25519 public key. Keep the
signing key and all pilot profiles outside the repository. Sign the canonical
JSON manifest excluding its signature (sorted keys, compact separators,
ASCII), verify it on the client, and stage the executable by its signed size
and SHA-256. Upload the executable first and publish the manifest last. The
first launcher that understands this feed still has to be installed once.
