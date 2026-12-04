"""Reading a cycle's data directory and writing the decisions file."""
import csv
import glob
import json
import os


def _single(data_dir, pattern):
    hits = sorted(glob.glob(os.path.join(data_dir, pattern)))
    if len(hits) != 1:
        raise SystemExit(f"{data_dir}: expected one file matching {pattern}, found {len(hits)}")
    return hits[0]


def read_csv(path):
    with open(path, newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def load(data_dir):
    with open(_single(data_dir, "claims/batch_*.json")) as f:
        batch = json.load(f)["claims"]
    with open(_single(data_dir, "claims/history_*.json")) as f:
        history = json.load(f)["claims"]
    tables = os.path.join(data_dir, "tables")
    return {
        "batch": batch,
        "history": history,
        "ptp": read_csv(os.path.join(tables, "ptp_edits.csv")),
        "mue": read_csv(os.path.join(tables, "mue_values.csv")),
        "addon": {r["addon_code"]: set(r["primary_codes"].split())
                  for r in read_csv(os.path.join(tables, "addon_codes.csv"))},
        "x_codes": {r["hcpcs"] for r in read_csv(os.path.join(tables, "x_modifier_codes.csv"))},
        "reviews": read_csv(os.path.join(data_dir, "reviews", "medical_review.csv")),
    }


def write_decisions(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["claim_id", "line_no", "decision", "edit_code"])
        w.writerows(rows)
