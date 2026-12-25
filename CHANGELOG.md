# Changelog

## Unreleased

- Rebuilt Missions around separate solo and shared objectives, with a checklist for each pilot, links to flight evidence, and Atlas suggestions. If a mission action loses its response, the board lets pilots check the server state.

- The signed launcher download can report progress and be cancelled without replacing the current executable.

- Rebuilt Broadcast around three questions: who flies, what the vessel is doing and what to watch. The phase, one sentence and four readings that fit it share the first screen with the flight map. The other pilot is one click away, and a kept pilot stays kept while you glance at the other.
- An empty Broadcast explains itself: connected without a flight, an out-of-date signal, a signal lost in flight and a silent computer are now told apart. The last event and the other pilot's flight are offered instead of a blank panel.
- The Overview tells the evening: the course of both pilots' flights and up to five moments with their replay and newspaper issue. Reverted attempts are marked and left out of the tally. When both splashdown speeds were measured, the softest one wins.
- Added `GET /api/v1/evening`. The Overview shows local time. The Chronicle keeps UTC and says so.
- Added five career achievements for single feats: Big Hammer (a vessel of at least 160 t in the reading that confirmed its orbit), Return Ticket, Parallel Parking, Two Moons, One Ship and Running on Fumes. They need a known career save and, where two events are linked, the same vessel id.

## 1.3.0-alpha.2

- Rebuilt the Windows launcher around a first-run setup wizard, an everyday Play screen and separate Manage and Settings screens, in Polish and English, with a duck-in-orbit icon. It verifies approved components by SHA-256, never changes mods without consent, supports several profiles and a self-hosted server, and keeps the 1.x connection mechanism.
- Enabled stock Kerbin orbit detection for sessions hosted by the community launcher.
- Fixed the Atlas Map label and made the portal respect the browser language. Saved language preferences and configured pilot names still take precedence.
- Allowed the solo Kerbin orbit objective to use legacy telemetry where no career has been identified. Shared expeditions still require a matching career.
- Corrected newspaper wording around first orbits, touchdown measurements and evening highlights.

## 1.3.0-alpha.1

- Unified the server, collector, Windows launcher, game add-on and demo version.
- Added application CI on Windows and Linux and a Windows launcher ZIP check.
- Added an English launcher guide, compatibility FAQ and release test instructions.

- Added descent braking estimates, current-versus-planned course comparisons, and an independent 120-second telemetry review in Broadcast.

- The public presentation and offline demo now introduce PATO as a multiplayer campaign companion.
- Improved newspaper reading on phones, structured long columns and links between episodes of recurring stories.
- Added editorial stories grounded in campaign history, achievements and the shared Mun mission.
- Added a solo Kerbin orbit and a two-pilot Minmus expedition. New missions use career and campaign evidence, reflect reverts, and link to recent results, Science and SCANsat.
- Added pilot passport filters and conservative, continuous-observation flyby stamps.

## Public 1.2 line

- Added Mission Control and Broadcast, then expanded Broadcast with environmental telemetry and optional orbital forecasts.
- Added Universe Atlas, shared missions, Science Atlas, pilot and agency achievements, and flight identity.
- Expanded the Chronicle with event photos, replays, crash analysis, docking and reverted attempts.
- Added procedural newspapers, two editorial voices, optional private artwork packs and evening summaries.
- Added source for the community Windows host-and-guest launcher and an offline public demo.

## Alpha release checklist

- Run the fictional demo and authenticated server smoke tests on the release commit.
- Validate a two-pilot KSP session with the supported Telemachus version, including docking, science attribution and photographs when the optional add-on is installed.
- Record verified combinations and known limits in the release notes using the [real-game checklist](guides/REAL-PLAY-TESTS.md).
- Publish the source and build instructions. Include a community launcher archive only after verifying that build and its privacy checks.
- Link [installation](guides/SETUP.md) and [issue reporting](https://github.com/woitush/pato-live/issues).
