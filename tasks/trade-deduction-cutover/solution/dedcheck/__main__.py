"""python3 -m dedcheck <batch directory> --out <settlement.json>"""
import argparse

from .engine import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m dedcheck", description="Validate one deduction batch and write its settlement.")
    ap.add_argument("batch", help="batch directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write the settlement JSON")
    args = ap.parse_args(argv)
    write(run(args.batch), args.out)


if __name__ == "__main__":
    main()
