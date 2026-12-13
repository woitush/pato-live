"""Validate the public web tree or the final launcher archive."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pato.media import check_public_web, check_release_zip


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--zip", action="store_true")
    args = parser.parse_args()
    if args.zip:
        check_release_zip(args.path)
    else:
        check_public_web(args.path)
