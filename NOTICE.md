# Notices

## PATO LIVE

The source code, the page, the newspaper texts, the duck emblem (`pato/web/duck.svg` and the inline symbol in `pato/web/index.html`) and the event icons in `pato/web/app.js` were written for this project and are covered by the MIT license in [LICENSE](LICENSE).

## Illustration

`pato/web/press/kerbin.jpg` (four drawings on one sheet: launch, landing, splashdown, orbit) was generated for this project on 8 December 2026 with OpenAI's image generation in ChatGPT. The original file carried a C2PA manifest that says so (`digitalSourceType: trainedAlgorithmicMedia`); the JPEG in this repository is a re-encoded copy without that manifest. It was not made from Kerbal Space Program assets and shows no characters from the game. The same picture is embedded in `docs/index.html`. Whether a machine-generated picture is protected by copyright depends on the jurisdiction; the project claims no more than the MIT license above gives.

## Promotional fan art

The promotional mission-control whiteboard (`guides/presentation-whiteboard.webp`)
is project-owner-supplied AI-generated fan art. Kerbal Space Program and
its characters belong to their respective rights holders. Its editorial use
by this unofficial non-commercial project is separate from the MIT software
license. Other locally supplied editorial illustrations are outside this repository.

## Map textures

The textures of the 17 bodies in the map (`pato/web/atlas/tex/*.webp`) are made by the noise recipes in `pato/web/atlas/textures.js`, written for this project, and baked by `tools/bake_textures.py`; `tex/manifest.json` lists every file with its size and SHA-256. No texture, height map or other file from Kerbal Space Program was read, traced or copied, and no image model was used. They are artistic interpretations, not maps of the bodies' terrain, and the map says so. They are covered by the MIT license in [LICENSE](LICENSE).

## Fonts

No font files are included. The page uses fonts installed on the viewer's system.

## Third-party software

Nothing third-party is bundled in this repository. The launcher ZIP that `launcher/build.ps1` produces is different: it contains the unmodified Telemachus Reborn v1.12.0 release archive with its own notices, and the Python packages from `launcher/requirements-build.txt` (among them Magic Wormhole, Twisted, cryptography and pywin32) with their licenses collected in its `licenses/` folder. `requirements.txt` installs these packages from PyPI under their own licenses: FastAPI, Starlette, Pydantic, Uvicorn and their dependencies. `requirements-test.txt` adds Playwright, psutil and httpx for the tests.

The collector reads data from Telemachus Reborn, a mod you install yourself from <https://github.com/TeaGuild/Telemachus-1>. It is not part of this repository.

## Trademarks

See [UPSTREAM.md](UPSTREAM.md) for the versions and roles of external projects.

Kerbal Space Program is a trademark of its owner. PATO LIVE is an unofficial fan project, not affiliated with or endorsed by the makers of Kerbal Space Program, Telemachus or Luna Multiplayer.

## Operator-supplied media

Local [PATO Media Packs](guides/MEDIA-PACKS.md) have their own rights and provenance. The PATO software license does not grant rights to operator-supplied images or authentic gameplay photos.
