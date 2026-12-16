# Press photos: the archive and the newspapers

PATO Press Photo Archive is a bank of press pictures for PATO Official and The
Kerbin Times. This guide is the contract between the archive
(`tools/photo_archive.py`) and the press engine (`pato/press.py`, guides/PRESS.md).

**Status: archive ready; the engine does not print pictures yet.** Everything
under "Engine" below is the agreed design for when it does.

## Where things live

The pictures never live in this repository. Most of them cannot be
redistributed (see "Rights"), and the repository is public.

| What | Where |
|---|---|
| Tool, tests and this contract | the repository: `tools/photo_archive.py`, `tests/test_photo_archive.py` |
| Input: unsorted images, never changed | any folder; `--input` or `PATO_PHOTO_INPUT` |
| The archive: originals, WebP, manifest, gallery, reports | any folder outside the repository; `--archive` or `PATO_PHOTO_ARCHIVE` |
| A public subset for the demo | only what `photo_archive.py export` writes |

The tool needs Pillow (`tools/photo-requirements.txt`). The server does not and
never will: pictures are prepared ahead of time, never generated or resized
while PATO LIVE runs.

## Archive layout

```
originals/<id>--<slug>.<ext>   byte copy of the input file
web/<id>--<slug>.webp          up to 1600 px wide, proportions kept
thumb/<id>--<slug>.webp        up to 800 px wide
catalog/catalog.json           what each picture shows and what may be done with it (written by people)
catalog/external.json          sources outside the archive, as links only
manifest.json                  everything above, merged; the only file the engine reads
galeria.html                   static gallery, the manifest embedded
ASSET_RIGHTS.md, reports/      rights table, coverage, sources
state/                         what has been scanned, so a rescan only takes new files
```

An **id** is `pato-` and the first 12 hex digits of the SHA-256 of the
original file. It never changes. The slug, and so the file names, can be
changed in the catalog; the engine stores ids, never paths.

## Manifest (`pato-photo-archive/1`)

```json
{
  "schema": "pato-photo-archive/1",
  "encode": {"version": 1, "web_width": 1600, "thumb_width": 800, ...},
  "categories": [...], "statuses": [...], "kinds": {...}, "press_map": {...},
  "assets": [{
    "id": "pato-1dd429370e0d", "slug": "...", "review": "described | pending",
    "title": "...", "description": "...", "alt": {"pl": "...", "en": "..."},
    "categories": ["press_conference", "crash"], "tags": [...],
    "vehicle_types": [...], "bodies": [], "characters": [...],
    "humor": 0-3, "mood": "awkward", "fit": {"official": 0-3, "times": 0-3},
    "kind": "ai_illustration", "kind_label": "Ilustracja poglądowa (AI)",
    "depicts_incident": true, "incident": "crash",
    "best": true, "variant_of": null, "similar_to": [...],
    "origin": {"type", "tool", "statement", "source_url", "author", "license",
               "attribution", "source_files", "ingested_at", "source_missing"},
    "rights": {"status", "reason", "ksp_ip", "third_party_marks", "watermark", "public_ok"},
    "files": {"original": {...}, "web": {"path", "width", "height", "bytes"}, "thumb": {...}},
    "sha256": "...", "dhash": "...", "encode_version": 1
  }],
  "external": [{"id", "title", "platform", "url", "author", "license",
                "attribution", "categories", "status", "reason", ...}],
  "problems": [...]
}
```

- `bodies` lists only bodies recognisable in the picture. Empty means "not
  shown or not recognisable", never "anywhere".
- `fit` 0 means that paper would not print the picture.
- `kind` is one of `game_screenshot`, `fan_render`, `ai_illustration`,
  `satire`, `photo_reference`. The page always shows `kind_label`, so a reader
  can tell a real screenshot from an illustration.
- `depicts_incident` is true when the picture shows a crash, a failure or
  anything the chronicle would have to confirm. `incident` names which one
  (`crash`, `deorbit`, `fuel_out`).

## Rights

| Status | Private server | Public demo, repository, installers |
|---|---|---|
| PUBLIC_APPROVED | yes | yes, only through `export`, with attribution |
| PRIVATE_ONLY | yes, if the instance allows it | never |
| RIGHTS_UNVERIFIED | never | never |
| REFERENCE_ONLY | never | never |

- Pictures are not covered by the project's MIT licence.
- Anything showing Kerbals, KSP parts, logos or names (Take-Two Interactive's
  property) is PRIVATE_ONLY at most, however it was made.
- A new picture is RIGHTS_UNVERIFIED until a person describes it in the catalog.
- `export` copies PUBLIC_APPROVED pictures without game assets, and never the originals.
  It builds the export in a new folder beside `--to` and then puts it in
  place of the old one, so a picture that lost its approval disappears on the
  next export. `--to` must be new, empty or an earlier export (only
  `manifest.json`, `web/` and `thumb/`), and outside the archive; anything
  else is refused. Every file path must have the form
  `web|thumb/<id>--<slug>.webp` of its own picture and stay inside the archive.
- The exported `manifest.json` keeps only what the engine and attribution
  need: the picture fields of the manifest above without `notes`,
  `dhash` and `duplicate_files`; `origin` with `type`, `tool`, `source_url`,
  `author`, `license` and `attribution`; `rights` without `reason`; `web` and
  `thumb` files. `similar_to` and `variant_of` name only exported pictures.
  Source file names, the origin statement and the reasons for rights
  decisions stay in the private archive.

## Engine

### Choosing a picture

`photo_archive.select()` is the reference implementation. In order:

1. Only `review = described` pictures whose status the instance allows. The
   default is `PUBLIC_APPROVED`. A private instance may add `PRIVATE_ONLY`
   with a setting such as `PATO_PHOTOS_ALLOW=PUBLIC_APPROVED,PRIVATE_ONLY`.
2. The edition's category maps to picture categories (`press_map`). For
   example, `launch` maps to `launch`; `orbit` to `orbital_flight`,
   `space_station` or `satellite`; `summary` to `headquarters`,
   `mission_control`, `press_conference` or `newsroom`.
3. A picture with `depicts_incident` illustrates only its own incident, and
   only when that incident is published. A wreck never appears beside an
   ordinary or hard landing.
4. If the picture shows a body, it must be the event's body.
5. `fit[voice] = 0` excludes it for that paper. Official and the Times choose
   separately, so the same event can get a proud launch photo in one paper
   and a nervous press conference in the other.
6. Only one picture from each `variant_of` group.
7. Freshness first, as with text fragments: the picture printed longest ago
   (or never), then the higher `fit`, then `best`. Ties are settled by a
   random choice seeded with the edition. The choice is deterministic.

Vehicle type plays no part yet, because the chronicle does not know it. Humour
and motif matching can come later from `humor`, `mood` and `tags`.

### Keeping the archive stable

- At compose time the edition stores its choice with the text:
  `data.photos = {"official": {"id": ..., "sha256": ...}, "times": {...}}`.
  It is never chosen again. A library update does not change old editions.
- Usage is kept like `press_usage`, in a `photo_usage(id, last_issue, uses)`
  table, for freshness.
- If a stored picture is later missing from the archive, or its status is no
  longer allowed, the edition shows no picture. It never shows another one.
  Rights come before archive stability.

### Article contract (proposed, optional field)

```json
"photo": {
  "id": "pato-a8c0d7bef49a",
  "src": "/photos/pato-a8c0d7bef49a/web?v=1",
  "thumb": "/photos/pato-a8c0d7bef49a/thumb?v=1",
  "width": 1600, "height": 900,
  "alt": "text from alt.pl or alt.en",
  "kind_label": "Ilustracja poglądowa (AI)",
  "credit": "attribution, when the licence requires it"
}
```

- The server serves `/photos/{id}/{web|thumb}` from `PATO_PHOTO_ARCHIVE` and
  checks the status on every request.
- The id is content-addressed and `v` is the encode version, so the server can
  send `Cache-Control: public, max-age=31536000, immutable`.
- The page uses `<img loading="lazy" decoding="async">` with `width` and
  `height`, and `srcset` (thumb 800w, web 1600w).
- Captions never repeat what is written inside the picture (screens,
  telemetry, signs). Those numbers are fiction and are not chronicle facts.

### Not yet

- The server reads no manifest and the Article contract has no `photo` yet
  (`pato/web/app.js` is untouched).
- Incidents are unpublished (guides/PRESS.md, "Incidents"), so incident
  pictures wait as well.
