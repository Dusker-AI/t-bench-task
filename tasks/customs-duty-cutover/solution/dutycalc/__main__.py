"""python3 -m dutycalc <batch directory> --out <duties.csv>"""
import argparse

from .calc import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m dutycalc", description="Audit one broker export (CTP-2026).")
    ap.add_argument("batch", help="batch directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write duties.csv")
    args = ap.parse_args(argv)
    write(run(args.batch), args.out)


if __name__ == "__main__":
    main()
