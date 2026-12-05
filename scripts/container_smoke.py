import argparse
import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            with urlopen(base + "/readyz", timeout=2) as response:
                if response.status == 200:
                    break
        except (URLError, TimeoutError):
            pass
        time.sleep(0.5)
    else:
        raise TimeoutError("Model did not become ready")

    request = Request(
        base + "/predict",
        data=b'{"dep_hour":12,"is_weekend":0}',
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        result = json.load(response)
    probability = result["delay_probability"]
    if type(probability) not in (int, float) or not 0 <= probability <= 1:
        raise ValueError("Invalid delay probability")
    for key in ("model_version", "request_id"):
        if not isinstance(result[key], str) or not result[key].strip():
            raise ValueError(f"Missing {key}")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
