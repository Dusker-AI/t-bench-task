"""python3 -m royalties <period directory> --out <statements.json>"""
import argparse

from .engine import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m royalties", description="Compute one period's writer statements.")
    ap.add_argument("period", help="period directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write the statements JSON")
    args = ap.parse_args(argv)
    write(run(args.period), args.out)


if __name__ == "__main__":
    main()
