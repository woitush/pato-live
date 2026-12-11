# PATO Flight Photos for KSP 1

The add-on captures the rendered KSP window once for each confirmed launch,
orbit insertion or landing. Screenshots are optional and have no periodic
capture loop. The game checks a local request directory during flight. PATO
asks for a frame only after recording the event. The frame may therefore be
a few seconds later than the initial liftoff or surface contact. If the player
has switched vessel, body or game time in the meantime, the add-on skips it.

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

## Build from source

Use your licensed KSP 1.12.5 installation to supply assembly references.
The build produces only the PATO DLL and does not redistribute game assemblies.

```powershell
.\ksp-photos\build.ps1 -KspFolder 'C:\Games\Kerbal Space Program' -PackageFolder '.\photo-build'
```
