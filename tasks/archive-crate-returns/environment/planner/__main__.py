import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--out", required=True)
    parser.parse_args()
    raise SystemExit("not implemented")


if __name__ == "__main__":
    main()
