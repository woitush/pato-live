"""Offline release operations. Secrets are written only to a new private file."""

import argparse
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile


def create_env(path):
    with os.fdopen(
        os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
        "w",
        encoding="ascii",
    ) as f:
        f.write(
            "PATO_P1_NAME=Gracz 1\nPATO_P2_NAME=Gracz 2\n"
            "PATO_PORT=8790\nPATO_DB=pato.db\nPATO_STOCK_KERBIN=1\n"
        )
        for player in ("P1", "P2"):
            for role in ("VIEW", "INGEST"):
                f.write(f"PATO_{player}_{role}={secrets.token_urlsafe(36)}\n")


def rotate(path, key):
    rows = path.read_text(encoding="ascii").splitlines()
    matches = [i for i, line in enumerate(rows) if line.startswith(key + "=")]
    if len(matches) != 1:
        raise ValueError("Brak jednoznacznego wpisu")
    rows[matches[0]] = key + "=" + secrets.token_urlsafe(36)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write("\n".join(rows) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def snapshot(src, dst):
    if not src.is_file():
        raise ValueError("Brak bazy źródłowej")
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the name exclusively. Failure removes only our newly created file.
    os.close(os.open(dst, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    source = target = None
    good = False
    try:
        source = sqlite3.connect(
            src.resolve().as_uri() + "?mode=ro", uri=True, timeout=2
        )
        target = sqlite3.connect(dst)
        source.backup(target, pages=128, sleep=0.1)
        if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Błąd integralności")
        if target.execute("PRAGMA user_version").fetchone()[0] not in (1, 2, 3, 4, 5, 6, 7, 8):
            raise ValueError("Nieznany schemat")
        target.execute("SELECT id FROM events LIMIT 1")
        target.execute("PRAGMA journal_mode=DELETE")
        good = True
    finally:
        if source:
            source.close()
        if target:
            target.close()
        if not good:
            dst.unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("init-env").add_argument("path", type=Path)
    change = sub.add_parser("rotate")
    change.add_argument("path", type=Path)
    change.add_argument(
        "key",
        choices=[f"PATO_{p}_{r}" for p in ("P1", "P2") for r in ("VIEW", "INGEST")],
    )
    for name in ("backup", "restore"):
        cmd = sub.add_parser(name)
        cmd.add_argument("source", type=Path)
        cmd.add_argument("destination", type=Path)
    a = p.parse_args()
    if a.action == "init-env":
        create_env(a.path)
    elif a.action == "rotate":
        rotate(a.path, a.key)
    else:
        snapshot(a.source, a.destination)
