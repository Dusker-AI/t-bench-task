"""python3 -m rater --batch <batch directory> --out <charges.csv>"""
import argparse

from .rate import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m rater", description="Rate one batch of CPS packages.")
    ap.add_argument("--batch", required=True, help="batch directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write charges.csv")
    args = ap.parse_args(argv)
    write(run(args.batch), args.out)


if __name__ == "__main__":
    main()
