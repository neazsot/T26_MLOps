import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def check(base_url, name, payload, expected):
    request_id = f"lr7-{name}"
    request = Request(
        base_url.rstrip("/") + "/predict",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Request-ID": request_id},
    )
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as exc:
        response = exc
    with response:
        body = json.load(response)
        status = response.status
        header = response.headers.get("X-Request-ID")

    if status != expected or header != request_id or body.get("request_id") != header:
        raise ValueError(
            f"{name}: unexpected status or request ID ({status}, {header})"
        )
    if expected == 422 and (
        body.get("error_code") != "validation_error" or not body.get("details")
    ):
        raise ValueError(f"{name}: invalid error response")
    if expected == 200:
        probability = body["delay_probability"]
        if not 0 <= probability <= 1 or body["delayed"] != (
            probability >= body["threshold"]
        ):
            raise ValueError(f"{name}: invalid prediction")
        if not body["model_version"]:
            raise ValueError(f"{name}: missing model version")
    return {
        "case": name,
        "request": payload,
        "expected_status": expected,
        "actual_status": status,
        "X-Request-ID": header,
        "response": body,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    valid = {"dep_hour": 9, "is_weekend": 0}
    cases = [
        ("valid", valid, 200),
        ("hour_out_of_range", {**valid, "dep_hour": 24}, 422),
        ("unknown_field", {**valid, "actual_delay": 15}, 422),
        ("wrong_type", {**valid, "dep_hour": "9"}, 422),
    ]
    results = [check(args.base_url, *case) for case in cases]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
