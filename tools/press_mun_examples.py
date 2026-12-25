"""Play one fictional first expedition to the Mun through the real store and
write out the six columns the paper printed about it: the flyby, the orbit and
the landing, each in both papers.

    python tools/press_mun_examples.py --out PRASA-MUN-PRZYKLADY.md

The pilots, vessels and telemetry are invented. The events go in the way the
server records them (the event, then the achievements, then the paper) and
nothing in the output is edited by hand. No flight photos exist for invented
flights, so every cover shows its fallback and says so.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pato import editorial_cover  # noqa: E402
from pato.press import Press  # noqa: E402
from pato.store import Store  # noqa: E402

NAMES = {"p1": "Riva", "p2": "Milo"}
HOUR, DAY = 3600, 86400
# Three evenings of one fictional pilot: (vessel, [(kind, body, altitude m, touchdown m/s, minutes later)]).
EVENINGS = [
    ("Mewa 2", [("launch", "Kerbin", 90, None, 0), ("orbit", "Kerbin", 82_000, None, 9),
                ("flyby", "Mun", 2_300_000, None, 95), ("splashdown", "Kerbin", 0, 6.1, 140)]),
    ("Mewa 3", [("launch", "Kerbin", 90, None, 0), ("orbit", "Kerbin", 79_000, None, 8),
                ("orbit", "Mun", 31_000, None, 110), ("orbit", "Kerbin", 74_000, None, 160),
                ("splashdown", "Kerbin", 0, 5.4, 25)]),
    ("Mewa 4", [("launch", "Kerbin", 90, None, 0), ("orbit", "Kerbin", 80_000, None, 9),
                ("orbit", "Mun", 18_000, None, 105), ("landing", "Mun", 0, 4.2, 22)]),
]
STORIES = ("mun_flyby", "mun_orbit", "mun_landing")


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def play(store):
    t, seq = 1_766_000_000, 0
    with store.db:
        store.db.execute("UPDATE progression SET value=? WHERE key='activated'", (repr(float(t - 60)),))
    for night, (ship, events) in enumerate(EVENINGS):
        sid = f"p1-evening-{night + 1}"
        for kind, body, alt, touchdown, minutes in events:
            t += minutes * 60 + 30
            seq += 1
            reading = dict(session_id=sid, sequence=seq, observed_at_utc=iso(t), received_at=iso(t),
                           player_id="p1", source="demo", body=body, alt_m=alt, game_ut=float(t), vessel_name=ship)
            store.track["p1"].touchdown = None if touchdown is None else {"speed_m_s": touchdown}
            with store.db:
                store.persist("p1", reading, t, t, kind)
            store.update_achievements(t)
            store.write_press()
        t += HOUR
        store.tick(t)
        t += DAY - 4 * HOUR


def render(n, edition, article, lang):
    column = article if lang == "pl" else article["en"]
    story = edition["context"]["story"]
    cover = story.get("cover")
    shown = editorial_cover.for_article(cover, article)
    lines = [
        f"## {n}. {column['satire']}",
        "",
        f"*{article['editorial_voice']} · {lang.upper()} · wydanie {article['issue']} · {article['category']} · "
        f"{article['tier']} · scenariusz: {story['key']} · część {story['part']}*",
        "",
    ]
    lines += [p + "\n" for p in column["paragraphs"]]
    for extra in column["extras"]:
        lines += [f"> **{extra['title']}**  ", f"> {extra['text']}", ""]
    if cover:
        lines += [
            f"**Brief okładki ({cover['step']}):** {cover['shot'][lang]}  ",
            f"**Moment:** {cover['moment'][lang]}  ",
            f"**Kolejność źródeł:** {', '.join(cover['sources'])}  ",
            f"**Okładka w tym przebiegu:** {shown['source']} · {shown['caption'][lang]}",
            "",
        ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        store = Store(Path(tmp) / "pato.db", names=NAMES, press=Press(NAMES))
        try:
            play(store)
            rows = store.db.execute("SELECT tier, data FROM editions ORDER BY issue").fetchall()
            events = store.db.execute(
                "SELECT count(*) FROM events WHERE json_extract(data,'$.type')!='staging'").fetchone()[0]
        finally:
            store.close()
    editions = [json.loads(data) for tier, data in rows if tier != "folded"]
    printed = [e for e in editions if (e["context"].get("story") or {}).get("key") in STORIES]
    out = [
        "# PATO LIVE: pierwsza wyprawa na Mun, sześć wygenerowanych kolumn",
        "",
        "Wygenerowane przez `tools/press_mun_examples.py` z fikcyjnej kroniki (pilot Riva, statki „Mewa”), "
        "bez ręcznych poprawek. Przelot, orbita i lądowanie to trzy osobne wydania. "
        "Zdjęć z gry tu nie ma, więc każda okładka pokazuje swój wariant zastępczy.",
        "",
        f"W tym przebiegu {events} zdarzeń dało {len(editions)} wydań z własną stroną "
        f"(reszta trafiła do podsumowań wieczoru).",
        "",
    ]
    n = 0
    for edition in printed:
        for article in edition["articles"]:
            n += 1
            lang = "pl" if article["editorial_voice"] == "The Kerbin Times" else "en"
            out += [render(n, edition, article, lang), "---", ""]
    Path(args.out).write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"{n} columns from {len(printed)} editions written to {args.out}")
    return 0 if n == 6 else 1


if __name__ == "__main__":
    sys.exit(main())
