import argparse
import json
from pathlib import Path

from .clock import plan
from .eligibility import eligible_reports


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    shift = json.loads((args.scenario / "shift.json").read_text(encoding="utf-8"))
    with (args.scenario / "airchecks.jsonl").open(encoding="utf-8") as stream:
        reports = [json.loads(line) for line in stream if line.strip()]
    proofs = eligible_reports(shift, reports)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for action in plan(shift, proofs):
            stream.write(json.dumps(action) + "\n")


if __name__ == "__main__":
    main()
