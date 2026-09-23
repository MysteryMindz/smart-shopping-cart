from __future__ import annotations

import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a simulated smart-cart scan.")
    parser.add_argument("product_id", help="For example: oreo, lays, colgate, dettol, maggi")
    parser.add_argument("action", choices=("add", "remove"))
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/scans")
    args = parser.parse_args()

    sequence = ["A", "B"] if args.action == "add" else ["B", "A"]
    payload = {
        "sensor_sequence": sequence,
        "frames": [
            {"product_id": args.product_id, "confidence": confidence}
            for confidence in (0.96, 0.92, 0.89)
        ],
        "source": "command-line-simulator",
    }
    request = Request(
        args.url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            print(json.dumps(json.load(response), indent=2))
    except (HTTPError, URLError) as error:
        raise SystemExit(f"Could not reach the cart server: {error}") from error


if __name__ == "__main__":
    main()
