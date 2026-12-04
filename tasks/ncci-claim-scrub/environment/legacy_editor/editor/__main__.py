"""Command line: python3 -m editor --data <cycle data directory> --out <decisions.csv>"""
import argparse

from .engine import run
from .io import write_decisions


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m editor", description="Run the pre-payment claim editor on one cycle.")
    ap.add_argument("--data", required=True, help="cycle data directory (claims/, reviews/, tables/, reference/)")
    ap.add_argument("--out", required=True, help="where to write the decisions CSV")
    args = ap.parse_args(argv)
    write_decisions(run(args.data), args.out)


if __name__ == "__main__":
    main()
