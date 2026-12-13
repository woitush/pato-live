"""Private flight JPEGs, stored separately from Chronicle records."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import shutil

from PIL import Image


PHOTO_BYTES = 300_000
PHOTO_BUDGET = 600_000_000
PHOTO_KINDS = frozenset(("launch", "orbit", "landing", "splashdown", "crash"))
DISK_RESERVE = 128 * 1024**2
PHOTO_NAME = re.compile(r"[0-9a-f]{64}\.jpg")


def clean_jpeg(data):
    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as image:
            if not (1 <= image.width <= 1280 and 1 <= image.height <= 1280):
                raise ValueError("Invalid photo dimensions")
            image.load()
            clean = image.convert("RGB")
            for quality in (78, 60, 42):
                with BytesIO() as output:
                    clean.save(output, "JPEG", quality=quality)
                    if output.tell() <= PHOTO_BYTES:
                        return output.getvalue()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid JPEG") from exc
    raise ValueError("Oversized JPEG")


class Photos:
    def __init__(self, directory, budget=PHOTO_BUDGET):
        self.directory = Path(directory)
        self.budget = budget

    def path(self, event_id):
        return self.directory / (sha256(event_id.encode()).hexdigest() + ".jpg")

    def save(self, event_id, data):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = self.path(event_id)
        if target.exists():
            return
        if len(data) > self.budget:
            raise OSError("Photo exceeds storage budget")
        managed = []
        for path in self.directory.iterdir():
            if PHOTO_NAME.fullmatch(path.name.removesuffix(".tmp")) and path.suffix == ".tmp":
                path.unlink()
                continue
            if PHOTO_NAME.fullmatch(path.name) and not path.is_symlink() and path.is_file():
                info = path.stat()
                managed.append((info.st_mtime_ns, path, info.st_size))
        total = sum(size for _, _, size in managed)
        for _, path, size in sorted(managed):
            if total + len(data) <= self.budget:
                break
            path.unlink()
            total -= size
        if shutil.disk_usage(self.directory).free < DISK_RESERVE + len(data):
            raise OSError("Photo storage reserve")
        temporary = target.with_suffix(".jpg.tmp")
        try:
            with temporary.open("xb") as file:
                file.write(data)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
