# PATO Media Packs

Set `PATO_MEDIA_DIR` to an absolute directory outside the PATO checkout and
its web root. Create one subdirectory per pack. Copy
[media-pack.example.json](media-pack.example.json) into it as `manifest.json`,
add your images, then restart PATO. For example, put the `press-office` pack
in `/var/lib/pato/media/press-office/`. The server and demo also work without any packs.

Each pack has `version: 1`, a unique `id` matching its directory, and an
`assets` array. Image IDs are unique within a pack. Use lowercase letters,
digits, underscores or hyphens for IDs, with a letter or digit first.
Paths are relative to the pack folder and must resolve inside it. Use a
single-frame WebP, PNG or JPEG with at most eight megapixels and 8 MB.
PATO logs a warning and skips an invalid pack.

- `categories` holds editorial categories such as `landing_hard`.
- `events` holds Chronicle event types such as `launch`, `orbit` or `landing`.
- `locations` holds body names such as `Kerbin` and `Mun`. An empty list
  leaves the illustration available for any body.
- `characters` documents the people depicted. PATO does not infer a game's
  crew from editorial prose.

PATO ranks eligible images by editorial category, event type and body, and
prefers images that did not appear in the last three editions. At publication,
the article stores its `media_id` (`pack-id:asset-id`) and content SHA-256.
Changing the library leaves published text and references intact. Use a new
asset ID when you revise a picture.

The live paper rotates by issue number between text-only, game-photo-first
and illustration-first editions. Illustrated editions can fall back to the
other source for that event, or show only text if neither image is available.
The proportions are approximate because folded editions can leave gaps in the
numbering and assets depend on what was recorded. An in-game photo links to the
authenticated Chronicle frame and can appear once the collector uploads it.
The public demo uses bundled artwork.

## Rights and provenance

| Manifest kind | Distribution | Use |
| --- | --- | --- |
| `public` | `approved` | Illustration with documented permission for public redistribution. Local packs still stay outside public builds. |
| `private` | `restricted` | Illustration for authorized viewers on your own PATO instance, including fan art with KSP characters. |
| `screenshot` | `restricted` | Optional catalog metadata for real gameplay images. It is never picked as an illustration for an unrelated event or served by the media pack endpoint. Authentic Chronicle photos use [the flight photo add-on](../ksp-photos/README.md) and its separate 600 MB store. |

For every entry, record `provenance.source` and `provenance.credit`.
For a public image set `provenance.permission` to the applicable license or
a written permission reference and keep attribution alongside the file.
For generated images, record who supplied the image and the generator.
The manifest records the operator's classification and grants no rights.

The software's [MIT license](../LICENSE) covers PATO code. Review third-party
art separately. The publisher's [fan-content policy](https://support.privatedivision.com/hc/en-us/articles/37998960126099--General-Policy-on-posting-copyrighted-Private-Division-material)
describes non-commercial fan use and reserves the right to remove material.
Treat KSP characters, KSP fan art and gameplay footage as restricted in packs.

The public demo exporter uses the checked artwork listed in [NOTICE.md](../NOTICE.md)
and synthetic flight records. It never opens the operator's library. The
Windows launcher build validates the public image inventory before packaging
and checks its ZIP before publishing it. To ship new bundled illustrations,
review their source and permission first, update NOTICE and add the reviewed
pack under `pato/web/media/public/<pack-id>/`. Record the SHA-256 of
its manifest and each asset in `PUBLIC_PACK_HASHES` in `pato/media.py`.
A locally marked `approved` asset
does not enter this inventory automatically.
