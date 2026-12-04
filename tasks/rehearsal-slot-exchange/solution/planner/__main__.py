import argparse
import json
from pathlib import Path

from .approvals import authorized_moves
from .exchange import plan


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    shift = json.loads((args.scenario / "shift.json").read_text(encoding="utf-8"))
    with (args.scenario / "acceptances.jsonl").open(encoding="utf-8") as stream:
        reports = [json.loads(line) for line in stream if line.strip()]
    approvals = authorized_moves(shift, reports)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for action in plan(shift, approvals):
            stream.write(json.dumps(action) + "\n")


if __name__ == "__main__":
    main()
