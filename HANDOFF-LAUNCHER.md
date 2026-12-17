# Handoff: launcher 2.0 (branch `feature/launcher-experience`)

For Codex, who integrates. Base: `origin/main` 2153eb9. Not merged, not pushed,
no release published.

## Scope

The Windows launcher (`launcher/`, Python + Tkinter, PyInstaller onedir) is
rebuilt around three parts, in Polish and English:

1. **Setup wizard** on first run (or Settings → Run setup again): game folder
   and KSP version, approved components (install with SHA-256 check and
   consent), mods split into required / optional / unsupported / other,
   profile and language, play mode (host / join / own server), connection test
   and save. Nothing is written before the player clicks.
2. **Play** for every day: START SESSION repeats the last session; Host
   session, Join a friend, Open PATO LIVE, Invite over the internet / on LAN;
   readiness dots; optional KSP start; a status line with states Ready,
   Connecting, Waiting, Game, Live, No connection, Error, plus Retry and
   Diagnostics links.
3. **Manage** (components and mods, updates, repair, diagnostics) and
   **Settings** (profiles, connection, backup, language and shortcut).

Visual identity: Mission Control navy and PATO yellow from
`pato/web/style.css`; dark title bar; icon “duck in an orbital ring” as ICO
(16–256) and PNG.

The 1.x connection mechanism is kept: `session.py` and `internet.py` are
unchanged except the self-hosted server addressing below, and the start,
connect, collect, invite and stop steps moved from the old window class into
`controller.py` without behavioural changes.

## Files

| File | What |
|---|---|
| `launcher/main.py` | Entry point: single-instance lock, `--play`, `--check-internet` (as before). |
| `launcher/app.py` | Window shell, side rail, screen switching, event polling, start/stop. |
| `launcher/controller.py` | Session logic from old `main.py`, no Tk. New: `watch()` re-checks the host/server every 10 s for guests and server sessions. |
| `launcher/wizard.py`, `play.py`, `manage.py`, `settings.py` | Screens. |
| `launcher/theme.py` | Palette, fonts, ttk styles, flat buttons, tabs, tables, status bar, dark modal dialogs. |
| `launcher/i18n.py` | PL/EN texts; English for the Polish messages raised by `session.py`, `internet.py`, `mods.py`. |
| `launcher/profiles.py` | Settings v2 (several profiles, last used), migration from the 1.x `launcher.dat`, self-hosted server validation. |
| `launcher/setup_checks.py` | KSP version, component state by file SHA-256, mod scan, readiness, diagnostics report without secrets. Read-only, no Windows APIs. |
| `launcher/mods.py` | Telemachus install/configure/prepare moved from `windows.py` (unchanged), plus `replace_mod` (backup outside GameData, restore on failure). |
| `launcher/components.json` | Manifest of approved components, roles and hashes. |
| `launcher/windows.py` | Telemachus code moved out (re-exported); added `export_profile`, `read_backup`. |
| `launcher/session.py` | `address()` / `client_trust()` accept `{"url": "https://…"}` for a self-hosted server (system + certifi roots, host name checked). |
| `launcher/assets/pato.ico`, `pato-*.png` | Icons; regenerate with `tools/make_launcher_icon.py` (Pillow). |
| `launcher/build.ps1` | `--icon`, bundles `assets/` and `components.json`. |
| `launcher/START.txt`, `guides/SETUP.md`, `CHANGELOG.md` | Updated for the new flow. |
| `tests/test_launcher.py` | Launcher tests (below). |
| `tests/windows_release.py` | Window title check accepts the wizard (`PATO LIVE · …`); checks the new bundled files. |

## Settings and data

- `%LOCALAPPDATA%\PATO Live Community\launcher.dat` (DPAPI). Version 2 keeps
  `keys` and `identities` (the host's secrets) at the top, shared by host
  profiles. The first start after the update copies the 1.x file once to
  `launcher.v1.dat`, then writes version 2. A version-1 file with a role
  becomes one profile and skips the wizard.
- Backups: `.patobak` is the DPAPI blob itself; it restores only on the same
  Windows account. Restore keeps `launcher.before-restore.dat`.
- A replaced Telemachus folder is renamed (atomic, same volume) to
  `<KSP>\PATO-backups\Telemachus-<time>`, beside GameData so KSP does not load
  it. If the rename fails (KSP holds a DLL), nothing changes.

## Tests

Run on Windows 10 19045, Python 3.13, venv from `launcher/requirements-build.txt`
+ `requirements-test.txt`:

- `python -m unittest discover -s tests`: all pass. `tests/test_launcher.py`
  (26 tests) covers the manifest against `MOD_SHA` and `build.ps1`, icons against
  the release image list, PL/EN completeness, KSP version, mod classification,
  Telemachus install/replace/rollback/locked folder, v1 → v2 migration, restore
  checks, server URL rules, diagnostics without secrets, and on Windows a real
  host + guest pair on loopback: wrong code, LAN code, used code refused,
  remembered host, host going away (guest watch reports it), host down,
  unreachable self-hosted server.
- GUI scenarios driven from source on a fake KSP folder with screenshots (the
  driver is not committed): first install through all six wizard steps
  (Telemachus installed from the pinned archive, host test on 127.0.0.1:18940),
  START SESSION as host (service up, portal opened, status Waiting), every
  Manage and Settings tab, PL/EN switch; reopening goes straight to Play;
  remembered host down shows No connection with Retry and Diagnostics; a real
  DPAPI 1.x `launcher.dat` migrates into a host and a join profile and keeps
  `launcher.v1.dat`.
- `launcher/build.ps1` + `tests/windows_release.py --gui-only`: PASS.
- Size and memory against a build of `origin/main` with the same tools: ZIP
  49.90 MB → 50.14 MB; idle process 70.4 → 71–72 MiB USS (wizard / Play).
- Independent review (Fable) found no blockers; its should-fix and minor
  findings are fixed: KSP check fails closed, atomic backup rename, stale host
  address falls back with a question, migration keeps both roles, invite
  dialog no longer stalls the event queue, missing archive message, test
  versus Start race, timestamped restore copy, fallback error box. A second
  Fable pass confirmed all nine and caught one regression (leaving Settings
  during a connection test left the launcher busy for good); fixed by freeing
  the flag in the worker. Remaining nits it noted, not changed: Start runs
  two short PowerShell checks on the UI thread (as 1.x did for one), and the
  missing-archive message comes after the join-code prompt.

Not run here: `--check-internet` (public Magic Wormhole relay; code path
unchanged), a real KSP flight, two physical PCs, Windows 11, high-DPI scaling.
Please include those in the Alpha acceptance run (`guides/SETUP.md` → Tests).

## Known limitations

- Only Telemachus is installable. The PATO add-on, SCANsat and Luna are
  detected, not installed. Nothing is downloaded: approved versions come with
  a PATO release (manifest + archive in the ZIP).
- The manifest's `unsupported` list is empty; the working rule is "Telemachus
  build whose DLL hashes differ from the approved one". Add entries only with
  evidence.
- The launcher still does not pass the KSP folder to the collector, so add-on
  photos, identity and forecasts do not flow through the launcher (same as
  1.x). Passing `ksp_folder=game` to `collect.run` in `controller.collect`
  would enable them; it changes behaviour, so it was left for a decision.
- A self-hosted server must be served at the root of an `https://` origin; the
  collector refuses paths.
- The diagnostics report is in English for both languages (it is for support).
- The guest/server watch checks every 10 s; a host that disappears is shown
  within about 10–20 s.
- `tests/test_launcher.py` session tests need the launcher build requirements;
  the CI regression job does not install them, so they are skipped there.
