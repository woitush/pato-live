# Alpha FAQ and compatibility

- **Demo.** Open the bundled HTML or [GitHub Pages](https://woitush.github.io/pato-live/) without installing KSP. The pilots and results are fictional.
- **Self-hosted server.** Use Python 3.13. See [Setup](SETUP.md) for private HTTPS, two player slots, updates, backups and recovery.
- **Pilots.** The community ZIP targets Windows x64, KSP 1.12.5 and Telemachus Reborn v1.12.0. It includes a Python runtime and Telemachus. The collector run from source requires Python on the pilot's computer.
- **Shared career.** Luna Multiplayer runs the game separately. Version 0.29.2 is the real-play test target. Both pilots should connect to the same Luna endpoint. The optional KSP add-on supplies campaign identity, photographs and extra forecasts. SCANsat 22.3 is the scan observation target.
- **Missions.** Shared expeditions need the PATO add-on on both pilot computers to confirm the same career. On a stock server that has never received a campaign ID and has no configured campaign, the solo Kerbin orbit can also count legacy telemetry. Explicit Science and Sandbox flights are excluded; old collectors cannot identify the game mode.
- **Observers.** Open Broadcast using viewer access and pin a pilot in Operator. Leave KSP closed on the viewing computer.

## First checks

| Symptom | Action |
| --- | --- |
| The launcher closes or mentions a missing file | Extract the whole ZIP again, including the `_internal` folder. Check the release SHA-256 if available. |
| The launcher cannot write into KSP | Close KSP and select a writable installation containing `KSP_x64.exe` and `GameData`. |
| No signal | Open a flight and power the Telemachus antenna. Check loopback and port with the [collector probe](../collector/README.md#check-telemachus-alone). |
| An expedition stage did not count | Check the assigned pilot and target, start time, campaign, game mode and revert state. |
| No docking in the Chronicle | Docking is hidden by default. Check your real mod setup before enabling `PATO_SHOW_DOCKING=1`. |

## Report a problem

Open a [GitHub issue](https://github.com/woitush/pato-live/issues) with the PATO version, OS, KSP version, relevant mods, steps, expected result and actual result. Say whether you used a real flight or the fictional demo. A redacted screenshot or short log excerpt is enough. Keep network details, profiles, invitation codes, saves and databases private.
