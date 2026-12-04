"""python3 -m carrierbill <period directory> --out <invoice.json>"""
import argparse

from .engine import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m carrierbill", description="Rate one billing period and write its invoice.")
    ap.add_argument("period", help="billing period directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write the invoice JSON")
    args = ap.parse_args(argv)
    write(run(args.period), args.out)


if __name__ == "__main__":
    main()
