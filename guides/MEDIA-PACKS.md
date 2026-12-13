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

- `categories` holds editorial categories such as `landing_hard` or `summary`.
- `events` holds Chronicle event types such as `launch`, `orbit` or `landing`.
  A picture with events shows that event and never illustrates another one.
- `locations` holds the bodies the picture shows or is about, such as `Kerbin`
  and `Mun`. An empty list means the scene could be anywhere (an office, a
  newsroom). A summary may use a picture of any body its evening reached.
- `characters` documents the people depicted. PATO does not infer a game's
  crew from editorial prose.

Optional editorial tags. Leave a list empty when the picture fits any value:

- `moods`: the character of the story the picture suits: `triumph` (firsts,
  records, a completed mission), `routine`, `homecoming` (a return to Kerbin),
  `mishap` (a hard landing), `disaster` (a crash) and `review` (the evening
  summary). A celebration never runs with a crash.
- `voices`: `official` for PATO Official, `times` for The Kerbin Times.
- `topics`: motifs and angles of the newsroom library, for example
  `insurance`, `fuel_sales`, `presser`, `investigation`, `scandal`, `kpi`.
  Generic motifs such as `ads`, `statement` or `accounting` never make a
  picture fit on their own.
- `institutions`: institution IDs from `pato/newsroom/lexicon.toml`, for
  example `insurer`, `fuel`, `leaks`, `oversight`, `press`. A brand that is not
  in the lexicon gets its own ID, so its advertisement never stands in for
  another brand's.
- `missions`: a mission name printed large in the picture, on a banner, board
  or screen. The picture runs only when the ship's name contains it, ignoring
  case, spaces and punctuation (`Duna-1` matches a ship called "Duna 1").
  Record small hull markings in `notes` instead.
- `roles`: `figure` (default) for article pictures, `ad` for an illustrated
  advertisement. Both are allowed.
- `group`: an ID shared by close variants of one scene. A group counts as one
  picture against repetition.
- `notes`: free text for the operator. PATO ignores it.

## How the paper picks pictures

Each column gets its own picture: PATO Official one that suits a statement,
The Kerbin Times one that suits satire. A picture qualifies only if it shows
the right body, the mission actually flown (when it names one) and a story of
the same character, in the right column. A report on a flight needs a picture
of its category or event type. A column whose headline is about one of the
agency's institutions, a scandal or an interview may also use a picture that
only matches its topics or institutions. Advertisements get a picture only
when one matches the advertised business.

Among qualifying pictures, PATO scores the match (category, event, body,
institutions, topics, mood, column) and subtracts a penalty for earlier use:
heavy for the last few editions, lighter for how often it ran in the last 200,
and half for a variant of the same group. A picture from the edition right
before, or a variant of its scene, never runs again at once. Two columns of one
edition never share a picture. Ties go by a hash of the edition, not by name.

Feature, special and summary editions get a second illustration in The Kerbin
Times. At publication each article stores `media_id` and `media_digest` of its
lead picture, `media_more` for the extra ones, `media_lead` (`photo` or
`illustration`), and an advertisement stores its own `media_id`. The edition
lists every picture it used in `media`. Changing the library leaves published
text and references intact. Use a new asset ID when you revise a picture.

### For a longer edition

`MediaPacks.pick(db, MediaRequest(...), count, exclude, history)` returns up to
`count` pictures, best first. `MediaRequest` takes `kind`, `category`,
`bodies`, `ship`, `moods` (see `moods_for`), `voice`, `topics`,
`institutions`, `focus` (`event` or `satire`), `role` (`figure` or `ad`) and a
`seed`. Pass the IDs already used in the edition as `exclude` and one
`History(db)` for all picks of an edition. `MediaRequest.lead` says whether
the piece leads with the game's own frame.

## How the page shows them

An authentic in-game frame carries the badge "In-game photo" and names the
pilot and time; an illustration is labelled as fiction. A report on a flight,
a success or an incident leads with the frame when the add-on sent one and
prints it in PATO Official first; a column about the agency's institutions,
a scandal or an interview leads with its illustration. A crash always leads
with its frame. Longer editions show their extra pictures between paragraphs.
The evening summary appears in the paper where its evening ended, with up to
three frames of that evening's flights. An illustration that fails to load
falls back to the frame and the other way round; without either the column
prints text only. An in-game photo links to the authenticated Chronicle frame
and can appear once the collector uploads it. The public demo uses bundled
artwork.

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
