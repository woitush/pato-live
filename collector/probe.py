import argparse
import json
import sys
from mod import PROBE, batch, listener_check

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mod", default="http://127.0.0.1:8085")
    args = parser.parse_args()
    try:
        listener_check(args.mod)
        result = batch(args.mod, PROBE)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        required = ("version", "game_ut", "vessel_name", "body", "situation", "alt_m")
        sys.exit(
            0
            if all(result.get(k) is not None for k in required)
            and result.get("antenna") == 0
            else 2
        )
    except Exception as error:
        print(
            "PENDING: sprawdz lokalny bind, port, proces KSP i mod.",
            type(error).__name__,
        )
        sys.exit(1)
