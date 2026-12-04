"""python3 -m rxaudit <batch directory> --out <results.csv>"""
import argparse

from .adjudicate import run, write


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m rxaudit", description="Audit one pharmacy batch of claims.")
    ap.add_argument("batch", help="batch directory (layout of /app/data)")
    ap.add_argument("--out", required=True, help="where to write the results CSV")
    args = ap.parse_args(argv)
    write(run(args.batch), args.out)


if __name__ == "__main__":
    main()
