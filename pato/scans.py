"""Shared SCANsat coverage. A pilot's observed passes only ever add cells."""
from base64 import b64decode, b64encode
from binascii import Error
import math
from pydantic import BaseModel, ConfigDict, Field, field_validator

WIDTH, HEIGHT = 360, 180
LAYER_BYTES = WIDTH * HEIGHT // 8
LAYERS = ("biomes", "terrain", "visual")
MASK_BYTES = LAYER_BYTES * len(LAYERS)
MASK_TEXT = MASK_BYTES * 4 // 3
BODY_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}$"
MAX_BODIES = 32


class ScanUpload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(pattern=BODY_PATTERN)
    mask: str = Field(min_length=MASK_TEXT, max_length=MASK_TEXT)

    @field_validator("mask")
    @classmethod
    def validate_mask(cls, value):
        try:
            if len(b64decode(value, validate=True)) == MASK_BYTES:
                return value
        except (ValueError, Error):
            pass
        raise ValueError("Invalid SCANsat coverage mask")


def record(db, player, upload, received):
    incoming = int.from_bytes(b64decode(upload.mask), "little")
    if not incoming:
        return
    with db:
        row = db.execute(
            "SELECT mask FROM scans WHERE body=? AND player=?", (upload.body, player)
        ).fetchone()
        old = int.from_bytes(row[0], "little") if row else 0
        if not row and db.execute("SELECT COUNT(*) FROM scans WHERE player=?", (player,)).fetchone()[0] >= MAX_BODIES:
            raise ValueError("SCANsat body limit reached")
        combined = old | incoming
        if combined != old:
            db.execute(
                """INSERT INTO scans VALUES (?,?,?,?)
                ON CONFLICT(body,player) DO UPDATE SET mask=excluded.mask, updated=excluded.updated""",
                (upload.body, player, combined.to_bytes(MASK_BYTES, "little"), received),
            )


def coverage(db, body):
    bodies = [row[0] for row in db.execute("SELECT DISTINCT body FROM scans ORDER BY body")]
    if body not in bodies and bodies:
        body = bodies[0]
    rows = db.execute("SELECT player, mask, updated FROM scans WHERE body=?", (body,))
    return dict(body=body, bodies=bodies, players={
        player: dict(mask=b64encode(mask).decode("ascii"), updated=updated)
        for player, mask, updated in rows
    })


def shared_cells(masks, layer):
    start = LAYERS.index(layer) * LAYER_BYTES
    shared = 0
    for mask in masks:
        shared |= int.from_bytes(mask[start:start + LAYER_BYTES], "little")
    return shared.bit_count()


def demo_coverage(body):
    """Two fictional surveys. The live demo and the standalone demo use these same cells."""
    if body != "Mun":
        body = "Mun"
    players = {}
    for p, pilot in enumerate(("p1", "p2")):
        mask = bytearray(MASK_BYTES)
        for layer in range(len(LAYERS)):
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    center = 125 + 55 * p + 18 * math.sin(y / 26 + p)
                    if abs(x - center) < 36 - 8 * layer and 14 + layer * 8 < y < 169 - p * 12:
                        index = layer * WIDTH * HEIGHT + y * WIDTH + x
                        mask[index // 8] |= 1 << (index % 8)
        players[pilot] = dict(mask=b64encode(mask).decode("ascii"), updated=None)
    return dict(body=body, bodies=["Mun"], players=players)
