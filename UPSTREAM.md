# Open-source collaboration

This register records how PATO LIVE uses other KSP projects and where a change
could be useful upstream.

| Project | Relationship | What PATO uses |
|---|---|---|
| [Telemachus Reborn](https://github.com/TeaGuild/Telemachus-1/tree/v1.12.0) | Runtime integration, upstream v1.12.0 tested | The collector reads the mod's local HTTP telemetry API. The launcher package ships the original upstream GameData archive with its notices. |
| [Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer/tree/0.29.2) | Optional interoperability, schema reviewed at tag 0.29.2 | The PATO backend reads the status JSON to display the fleet. The adapter was written for PATO and exercises the interface using a local fixture. |
| [LmpExporter](https://github.com/LunaMultiplayer/LmpExporter) | Research reference | Its documented metrics helped locate Luna's status data. PATO talks to Luna directly. |
| [KSA Operations Tracker](https://github.com/KSAMissionCtrl/OpsTracker) | Product inspiration | The online agency archive informed the shared mission and vessel history ideas. |
| [KSP-X Webcast](https://github.com/ealdr/KSP-x-webcast) and [ksp-dashboard](https://github.com/goldenffc/ksp-dashboard) | Product inspiration | The broadcast displays informed PATO's clickable sequence of flight events. |
| [Magic Wormhole](https://github.com/magic-wormhole/magic-wormhole/tree/0.25.0) | Launcher dependency, v0.25.0 | Invite-code pairing and the encrypted data connection. The Windows build collects dependency notices. |

## Contributing upstream

- Check the upstream license before reusing code or assets. For an adaptation,
  record the source path, author, exact revision and scope here. Keep the
  required copyright and license notices in the distributed files.
- Reproduce a problem against the relevant upstream version. A useful issue
  includes the environment, minimal steps, expected behavior and redacted logs.
- If a fix benefits upstream users, prepare a focused patch and test. Create a
  fork when it is needed for actual development. Review the proposed message,
  issue or pull request with Woitush before posting.

## Leads to verify

- **Luna status.** Verify on an isolated stock server that the vessel list can
  be read while two pilots change vessels and time-warp. If a documented field
  is missing, capture a reproducible example before proposing a change.
- **Telemachus vessel names.** Reproduce the stock craft name returned as an
  `#autoLOC_` key. Check whether the translation belongs in Telemachus or PATO
  before drafting an issue.
