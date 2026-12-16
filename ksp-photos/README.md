# PATO Flight Photos for KSP 1

The add-on captures the rendered KSP window once for each confirmed launch,
orbit insertion, landing or splashdown. Screenshots are optional and have no periodic
capture loop. The game checks a local request directory during flight. PATO
asks for a frame only after recording the event. The frame may therefore be
a few seconds later than the initial liftoff or surface contact. If the player
has switched vessel, body or game time in the meantime, the add-on skips it.

The add-on never changes what is on screen. While the map view or the pause
menu is open it holds the request for up to 20 seconds and takes the frame
once the flight view is back; after that the event stays without a photo.
A crash in the map view gets no frame. The frame shows the game as the
player sees it: the flight interface (navball, staging) and any window left
open, such as the Luna Multiplayer chat, are part of the picture.

For a crash, KSP captures at most one frame on the destruction event of the
active vessel. A frame waits briefly in a private local directory. The
collector uploads it only after confirming the same loss in the KSP/Luna log
and matching the vessel ID and timestamp. There is no frame buffer. The
Chronicle and newspaper use the same JPEG; the photo takes precedence over
editorial art for that crash. A scene change can leave the event without a
photo.


## Install for the permanent PATO server

1. Stop PATO before updating it. Use the same backup and rollback procedure as
   for a normal PATO update. Update the server to the version that provides
   the photo API and install its requirements.
2. Set `PATO_PHOTO_DIR` in the server configuration to a dedicated private
   directory outside Git and writable by PATO, for example `/var/lib/pato/photos`. Restart PATO.
   The proxy example permits 300,000-byte photo requests. If an existing
   proxy caps uploads at 4 KiB, update its PATO configuration and reload after
   validating it. Keep the existing private HTTPS endpoint.
3. On each pilot's PC, with KSP closed, copy the supplied `GameData/PatoFlightPhotos`
   directory into that KSP installation's `GameData`. The add-on has no parts
   and does not change saves. Use the standard Telemachus setup.
4. Update the collector. Set `ksp_photo_folder` in its `config.json` to the same
   KSP root directory. Start the collector as usual with the pilot's device token.
   Leave the setting empty to opt out on that PC.
5. After a confirmed event, open the Chronicle as an authenticated viewer. A
   thumbnail appears on the event once the JPEG arrives. Click it for the full
   frame. A missing frame leaves the event and replay usable.

Each frame is at most 1280 pixels on its longest side and 300,000 bytes. Upload
uses the token of the pilot who owns the event. The server validates and
re-encodes JPEGs, stripping metadata. The 600 MB decimal limit applies to the
live photo directory. PATO prunes its oldest JPEGs first and stops adding
photos when the filesystem is near its free-space reserve. Telemetry and
replays are stored separately. Include the photo directory separately if
you want image backups. Backup copies have their own storage budget.

## Flight forecast

The same DLL writes a small forecast for the flown vessel every four seconds
to `GameData/PatoFlightPhotos/PluginData/FlightPlan.json`. The collector
uploads it when `ksp_photo_folder` is set, and the Broadcast view shows it
while that pilot is online:

- After an undocking or a decoupling of two crewed or probe-controlled
  vessels: the lander and the orbiter, and while both are in orbit around the
  same body their closest approach (time, distance, relative speed).
- On a Kerbin-Mun-Kerbin trajectory: the flyby, and whether the current
  course returns into Kerbin's atmosphere, misses it, stays in orbit around
  the Mun or meets its surface. A return leg carries its periapsis over
  Kerbin, so a "free return" can be judged by how deep it enters.

The forecast follows the game's own patched conics on the current course. A
planned manoeuvre node ends it at the node.

The Flight Assist section adds two optional snapshots:

- **Braking margin** uses radar altitude, downward speed, mass, local gravity
  and the upward component of thrust. It estimates the distance to cancel
  vertical speed and the height remaining. In vacuum it uses the limited
  full throttle of ignited engines, except for engines with response time,
  a thrust curve or locked throttle. In those cases and in atmosphere it uses
  current output. The estimate assumes level terrain, constant mass and thrust.
  It excludes drag, propellant reserves and engine spool-up. It is shown during
  fresh, observed descent at physics warp up to ×4.
- **Maneuver comparison** projects the next node on KSP's own post-node patch.
  It can compare a Kerbin–Mun return or a closest approach to the identified
  companion. The player can also save a reference before a real correction and
  compare it with the current course afterwards. The forecast reads KSP's
  orbital solution without changing the course.

Update the PATO server before installing the updated add-on. An earlier server
may reject the two new fields. Earlier add-ons keep sending their existing
forecasts to the updated server. The telemetry review does not require the new
add-on. It freezes a copy of the active flight's most recent two minutes in the
browser while the live instruments keep updating.

The pair and the fact that the vessel has been to the Mun are kept in
`PluginData/FlightPlanState.txt`, so they survive a quickload, a visit to the
space centre or a switch to a distant vessel. The file holds vessel
identifiers and game times only. Delete it to forget a pair.

## Build from source

Use your licensed KSP 1.12.5 installation to supply assembly references.
The build produces only the PATO DLL and does not redistribute game assemblies.

```powershell
.\ksp-photos\build.ps1 -KspFolder 'C:\Games\Kerbal Space Program' -PackageFolder '.\photo-build'
```

## Vessel and save identity

The same DLL writes `GameData/PatoFlightPhotos/PluginData/Identity.json` in
flight whenever its content changes, and rewrites it about once a second
otherwise, so it never looks stale to the collector. It holds the active vessel's id, name and body, the game
mode (CAREER, SCIENCE_SANDBOX or SANDBOX) and a 16-character hash of the save
folder and seed. The save's name never leaves the PC. Under Luna Multiplayer the
game gets a new random seed on every connection. Instead, the add-on hashes
the connected server's IP address, port and game mode. Both pilots should
connect to the same endpoint. An address or port change starts a new identity
and two different universes hosted at the same endpoint share an identity. If
Luna's connection is unavailable, the add-on leaves the campaign unknown. The
raw server address is kept on the PC.
The collector attaches these values to a reading only while the file is at most
three seconds old and names the same vessel and body. Right after a sphere of
influence change the file can still name the old body; the vessel the collector
followed until then keeps its id. A reading that still gets no identity
continues its flight on the server under the vessel's name and keeps the
flight's id and campaign.
Dockings and undockings that the forecast reports are recorded as `docking` and
`undocking` events. The Chronicle shows them only with `PATO_SHOW_DOCKING=1`,
once real play has confirmed the detection. See [the real-play test plan](../guides/REAL-PLAY-TESTS.md).

## SCANsat coverage

In a Luna Multiplayer session with SCANsat installed, the DLL observes each
scan pass of the vessel the pilot is flying and records only the map cells
that pass newly set. Maps inherited from the save, background vessels and
spectating earn nothing. If SCANsat, Harmony or the Luna client is missing or
has an unexpected shape, `KSP.log` gets one line starting with `[PATO] SCANsat
coverage off` and the observer is not tried again until KSP restarts.

The masks hold only what was scanned during the current Luna connection: a
new connection starts them empty. They are written, one file per body, every
20 seconds while they change and when the flight scene ends, to
`GameData/PatoFlightPhotos/PluginData/ScanCoverage/<campaign>/`, where
`<campaign>` is the hash `Identity.json` carries.

The server keeps every uploaded cell for good, so the collector uploads only:

- files in the folder of the campaign that a fresh `Identity.json` names
  during this collector run, and
- files written since the collector started (two seconds of clock tolerance).

Without a fresh `Identity.json` since the collector started, nothing is
uploaded. Files from an earlier session, from another campaign, and the flat
`ScanCoverage/<body>.json` files of earlier add-on versions stay on the PC and
can be deleted. Campaign folders keep the collector from resending another
campaign's local files. The receiving PATO instance still pools the scans it
receives into one agency map. Send scans only to the PATO instance for the
Luna server you are playing on.
