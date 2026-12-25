"""The cover of a pilot's first expedition to the Mun.

A cover here is a request for a picture, never a picture. `brief` says exactly
which frame the desk wants for one milestone of the expedition (the flyby, the
orbit or the landing) and is stored with the story when it is written.
`resolve` decides, later and from what really exists, what the page may show:

1. the authentic frame the flight photo add-on took at this very event;
2. failing that, an editorial illustration the picture desk already chose for
   the column (it never shows another body or another kind of event);
3. failing that, a cover of type alone.

Nothing in this module draws, generates or assumes a picture. A caption calls
an image a photograph only in the first case, and only when the caller has
checked that the frame of this event is on disk.
"""

# The add-on photographs these events (photos.PHOTO_KINDS). A flyby has no
# frame of its own, so its cover always falls back.
FRAMED = frozenset({"orbit", "landing"})
SOURCES = ("event_frame", "illustration", "typographic")
STEPS = {"mun_flyby": "flyby", "mun_orbit": "orbit", "mun_landing": "landing"}

SHOT = {
    "flyby": dict(
        pl="Mun zajmuje około jednej trzeciej kadru po jednej stronie, z kraterami w skośnym świetle. "
           "Statek „{ship}” jest mały, ostry i w całości widoczny na tle czerni po drugiej stronie. "
           "Kerbin w tle jako tarcza lub sierp, jeśli geometria lotu na to pozwala.",
        en="The Mun fills about a third of the frame on one side, its craters in raking light. "
           "{ship} is small, sharp and wholly visible against black on the other side. "
           "Kerbin in the background as a disc or a crescent, if the geometry of the flight allows.",
    ),
    "orbit": dict(
        pl="Statek „{ship}” na pierwszym planie, w całości w kadrze. Pod nim zakrzywiony horyzont Muna "
           "z kraterami w skośnym świetle, zajmujący dolną połowę kadru. Widok z kamery zewnętrznej.",
        en="{ship} in the foreground, wholly in frame. Below it the curved horizon of the Mun, craters in "
           "raking light, filling the lower half of the frame. Seen from the external camera.",
    ),
    "landing": dict(
        pl="Statek „{ship}” na powierzchni Muna, w całości w kadrze, z własnym cieniem na gruncie. "
           "Horyzont w górnej jednej trzeciej kadru. Kerbin nad horyzontem, jeśli widać go z miejsca lądowania.",
        en="{ship} on the surface of the Mun, wholly in frame, with its own shadow on the ground. "
           "The horizon in the upper third of the frame. Kerbin above the horizon, if it can be seen from the site.",
    ),
}
MOMENT = {
    "flyby": dict(pl="Między wejściem w strefę wpływu Muna a jej opuszczeniem, przy tym samym locie.",
                  en="Between entering the Mun's sphere of influence and leaving it, on the same flight."),
    "orbit": dict(pl="Tuż po potwierdzeniu orbity Muna, przed jakimkolwiek kolejnym manewrem.",
                  en="Right after the orbit of the Mun is confirmed, before any further manoeuvre."),
    "landing": dict(pl="Po przyziemieniu i zatrzymaniu statku, bez płomienia silnika.",
                    en="After touchdown, with the vessel at rest and no engine plume."),
}
MUST_NOT = dict(
    pl=["kadr z innego lotu, innego statku lub innego ciała niebieskiego",
        "widok mapy orbitalnej zamiast statku",
        "grafika wektorowa lub rysunek udający zdjęcie",
        "podpis nazywający obraz fotografią, jeśli nie jest kadrem z tego zdarzenia"],
    en=["a frame from another flight, another vessel or another body",
        "the orbital map instead of the vessel",
        "vector artwork or a drawing passed off as a photograph",
        "a caption calling the image a photograph unless it is the frame of this very event"],
)
OPEN = dict(pl="Widoczność interfejsu gry w kadrze: decyzja redakcji jeszcze nie zapadła.",
            en="Whether the game's interface may show in the frame: the desk has not decided yet.")
NAMES = {"flyby": dict(pl="przelot obok Muna", en="flyby of the Mun"),
         "orbit": dict(pl="orbita Muna", en="orbit of the Mun"),
         "landing": dict(pl="lądowanie na Munie", en="landing on the Mun")}
CAPTION = {
    "event_frame": dict(pl="Kadr z gry z tego zdarzenia: {name}, statek „{ship}”.",
                        en="In-game frame of this event: {name}, {ship}."),
    "illustration": dict(pl="Ilustracja redakcyjna. Kadru z tego zdarzenia redakcja nie ma.",
                         en="Editorial illustration. The desk has no frame of this event."),
    "typographic": dict(pl="Okładka bez obrazu. Kadru z tego zdarzenia redakcja nie ma.",
                        en="A cover without a picture. The desk has no frame of this event."),
}


def brief(key, facts):
    """The frame the desk asks for, for one milestone story, or None.

    Only names from the chronicle go in: the vessel, the pilot, the body. The
    brief is plain data and is stored with the story, so a later change here
    never rewrites a printed edition's request.
    """
    step = STEPS.get(key)
    ship = facts.get("ship")
    if not step or not ship:
        return None
    names = dict(ship=ship)
    return dict(
        version=1,
        step=step,
        body="Mun",
        ship=ship,
        pilot=facts.get("pilot"),
        orientation="landscape",
        aspect="16:9",
        shot={lang: text.format_map(names) for lang, text in SHOT[step].items()},
        moment=dict(MOMENT[step]),
        must_not={lang: list(items) for lang, items in MUST_NOT.items()},
        open=dict(OPEN),
        # Order of preference. The add-on takes no frame at a flyby.
        sources=[s for s in SOURCES if s != "event_frame" or step in FRAMED],
    )


def frame_on_disk(photos, event_id):
    """Whether the add-on's frame of this very event is stored."""
    if not photos or not event_id:
        return False
    try:
        return photos.path(event_id).is_file()
    except OSError:
        return False


def resolve(cover, frame=False, illustration=None):
    """What the page may show for a cover, from what really exists.

    `frame` is whether the authentic frame of the same event is on disk (see
    `frame_on_disk`); `illustration` is the media id the picture desk chose for
    the column, if any. Returns the source, whether it is authentic, the media
    id of a fallback illustration, and an honest caption in both languages.
    """
    if not cover:
        return None
    if frame and "event_frame" in cover["sources"]:
        source = "event_frame"
    elif illustration:
        source = "illustration"
    else:
        source = "typographic"
    step, ship = cover["step"], cover["ship"]
    caption = {lang: text.format(name=NAMES[step][lang], ship=ship) for lang, text in CAPTION[source].items()}
    return dict(
        source=source,
        authentic=source == "event_frame",
        media_id=illustration if source == "illustration" else None,
        caption=caption,
    )


def for_article(cover, article, photos=None):
    """`resolve` for one printed column: its event's frame, else its illustration."""
    return resolve(cover, frame_on_disk(photos, article.get("event_id")), article.get("media_id"))
