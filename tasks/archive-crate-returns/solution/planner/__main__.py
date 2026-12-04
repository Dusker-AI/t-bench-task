import argparse
import json
from pathlib import Path

from .custody import read_ledger, resolve
from .schedule import plan


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = args.scenario
    shift = json.loads((source / "shift.json").read_text(encoding="utf-8"))
    ledgers = [read_ledger(source / filename) for filename in ("packing.jsonl", "receiving.jsonl")]
    proofs = resolve(shift["batches"], ledgers)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for action in plan(shift, proofs):
            stream.write(json.dumps(action, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
