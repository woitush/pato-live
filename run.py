import argparse
import os
from pathlib import Path
import uvicorn
from pato import __version__
from pato.app import make_app


def load_env(path):
    """Read KEY=VALUE lines of a local .env. Variables already set win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key, value.strip())


if __name__ == "__main__":
    load_env(Path(__file__).with_name(".env"))
    p = argparse.ArgumentParser()
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--demo", action="store_true")
    p.add_argument("--port", type=int, default=int(os.getenv("PATO_PORT") or 8790))
    a = p.parse_args()
    try:
        app = make_app(demo_mode=a.demo, stock=os.getenv("PATO_STOCK_KERBIN") == "1")
    except RuntimeError as error:
        # Missing secrets: say what to do instead of printing a traceback.
        raise SystemExit(str(error))
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=a.port,
        access_log=False,
        limit_concurrency=40,
        timeout_keep_alive=5,
        timeout_graceful_shutdown=4,
        proxy_headers=False,
    )
