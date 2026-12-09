# Collector

Runs on a player's PC next to the game. It reads the active vessel from Telemachus over `127.0.0.1` about once a second and posts the reading to the PATO server. It uses only the Python standard library, sends nothing to the game and stores nothing on disk except a small log.

It runs on Windows: before reading, it asks PowerShell which process owns the Telemachus port and continues only if that is `KSP_x64` listening on the loopback address.

## Start

1. Copy `config.example.json` to `config.json` and edit the two addresses:
   - `mod`: Telemachus, `http://127.0.0.1:PORT` (8085 by default).
   - `backend`: the PATO server. `https://…` for a server on another computer, `http://127.0.0.1:PORT` for one on this computer. Plain HTTP to any other host is refused.
2. Start KSP and go to a vessel.
3. Run `Start.cmd`, or `py -3 collect.py config.json`. Paste your collector token at the hidden prompt. It is the `PATO_P1_INGEST` or `PATO_P2_INGEST` value from the server's `.env`. The token is not written to a file. A script can pass it in the `PATO_TOKEN` environment variable instead of the prompt.
4. `Stop.cmd` or Ctrl+C stops the collector. The game keeps running.

## What it prints

| Line | Meaning |
|---|---|
| `telemetria podlaczona` | Readings from the game reach the server. |
| `oczekiwanie na lot` | Connected, but the game is paused or not in a flight scene. Checked every 10 s. |
| `brak polaczenia: <error>` | The mod or the server did not answer, or the server refused the reading (`HTTPError` with the status code). It retries, waiting up to a minute. |

The log is `config.log` next to the config, three files of 64 KiB at most.

## Check Telemachus alone

```powershell
py -3 probe.py --mod http://127.0.0.1:8085
```

prints one reading of every key the collector uses. Exit code 0 means the mod answered for an active vessel, 2 that it answered without one, 1 that it could not be reached or is not bound to the loopback address. `check_flight.py --mod … --seconds 30` reads once a second and prints how often each field was present; its summary contains no vessel or player names.

The amounts and capacities of fuel, oxidizer and electric charge are read every 3 s, everything else every second. If the mod answers slowly twice in a row the collector drops to one reading in 5 s.
