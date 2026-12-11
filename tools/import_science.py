"""Import a read-only Luna science snapshot into an existing PATO database."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pato.science import Catalog, read_luna


def run(database, snapshot, catalog=None):
    rows = read_luna(snapshot.read_text(encoding="utf-8-sig"))
    if not rows:
        raise ValueError("No complete science subjects in the Luna snapshot")
    compiled = Catalog.model_validate_json(catalog.read_bytes()) if catalog else None
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=rw", uri=True, timeout=5)) as db, db:
        db.executemany("INSERT OR REPLACE INTO science_seed VALUES (?,?,?,?)", rows)
        if compiled:
            db.execute("INSERT OR REPLACE INTO science_catalog VALUES (1,?)", (compiled.model_dump_json(),))
    print(f"Imported {len(rows)} Luna subjects.")
    if compiled:
        print(f"Catalogued {len(compiled.bodies)} bodies and {len(compiled.experiments)} experiments.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--catalog", type=Path)
    inputs = parser.parse_args()
    run(inputs.database, inputs.snapshot, inputs.catalog)
