#!/usr/bin/env python3
"""Verifier for customs-duty-cutover.

Runs the agent's calculator (the uploaded artifact /app/dutycalc) on every broker export, the visible Long Beach
batch and three hidden ones, exactly as the instruction states:

    cd /app && python3 -m dutycalc <batch directory> --out <duties.csv>

Every entry line and every entry is a test case: a line's set of (code, amount) rows, and an entry's set of fee
rows (line_no empty), must equal the expected sets. Reward 1 only if every case in every batch passes. The
calculator runs as the unprivileged user `runner` on a private copy of its input, so it cannot read the expected
duties.

Lenient on: row and column order, extra columns, header case, whitespace, BOM, `$` and thousands separators, zero
amounts, entry numbers written without hyphens, line numbers with leading zeros, an entry-level line_no written as
0, -, *, ENTRY or TOTAL, and the code aliases below.

Local use: DUTYCALC_PARENT, DUTY_BATCHES, DUTY_EXPECTED, DUTY_LOGS, DUTY_WORK, DUTY_RUN_AS ("" = no user switch).
"""
import collections
import csv
import json
import os
import shutil
import subprocess
import sys
from decimal import Decimal, InvalidOperation

PARENT = os.environ.get("DUTYCALC_PARENT", "/app")
BATCHES = os.environ.get("DUTY_BATCHES", "/tests/batches")
EXP_DIR = os.environ.get("DUTY_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("DUTY_LOGS", "/logs/verifier")
WORK = os.environ.get("DUTY_WORK", "/tmp/duty_runs")
RUN_AS = os.environ.get("DUTY_RUN_AS", "runner")
TIMEOUT = 60
CENT = Decimal("0.01")
ENTRY_LEVEL = {"", "0", "-", "*", "ENTRY", "TOTAL", "ALL"}
ALIASES = {"MFN": "DUTY", "REGULAR": "DUTY", "301": "S301", "SEC301": "S301", "SECTION301": "S301",
           "232": "S232", "SEC232": "S232", "SECTION232": "S232", "499": "MPF", "501": "HMF"}


def norm_entry(text):
    return "".join(ch for ch in text.upper() if ch.isalnum())


def norm_line(text):
    text = text.strip().upper()
    if text in ENTRY_LEVEL:
        return "entry"
    return str(int(Decimal(text)))


def rows_by_case(path):
    """{"ENTRYNO#line" or "ENTRYNO#entry": {(code, amount)}}; zero amounts ignored."""
    out, bad = collections.defaultdict(set), 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader, [])]
        need = ["entry_no", "line_no", "code", "amount"]
        if not all(h in header for h in need):
            raise ValueError(f"header {header} lacks {need}")
        idx = {h: header.index(h) for h in need}
        for raw in reader:
            if not raw or not "".join(raw).strip():
                continue
            try:
                eno = norm_entry(raw[idx["entry_no"]])
                line = norm_line(raw[idx["line_no"]])
                code = raw[idx["code"]].strip().upper().replace(" ", "").replace("_", "")
                code = ALIASES.get(code, code)
                amount = Decimal(raw[idx["amount"]].strip().replace("$", "").replace(",", "")).quantize(CENT)
            except (IndexError, InvalidOperation, ValueError):
                bad += 1
                continue
            if not eno:
                bad += 1
                continue
            if amount == 0:
                continue
            out[f"{eno}#{line}"].add((code, str(amount)))
    return out, bad


def run_calculator(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "batch")
    shutil.copytree(os.path.join(BATCHES, name), data)
    out = os.path.join(work, "duties.csv")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "dutycalc", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"calculator timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"calculator exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "calculator wrote no output file"
    return out, ""


def check(name):
    expected, _ = rows_by_case(os.path.join(EXP_DIR, name, "duties.csv"))
    with open(os.path.join(EXP_DIR, name, "case_tags.json")) as f:
        raw_tags = json.load(f)
    tags = {}
    for key, fams in raw_tags.items():
        eno, line = key.rsplit("#", 1)
        tags[f"{norm_entry(eno)}#{line}"] = fams
    cases = sorted(tags)
    result = {"passed": False, "test_cases": len(cases)}
    out, error = run_calculator(name)
    if error:
        result.update({"error": error, "cases_passed": 0, "cases_failed": len(cases)})
        return result, collections.Counter({f"{name}:calculator-failed": len(cases)})
    try:
        got, bad = rows_by_case(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "cases_passed": 0, "cases_failed": len(cases)})
        return result, collections.Counter({f"{name}:unreadable-output": len(cases)})
    failed, families = [], collections.Counter()
    for key in cases:
        if got.get(key, set()) != expected.get(key, set()):
            fams = tags.get(key) or ["untagged"]
            failed.append({"case": key, "case_families": fams,
                           "expected": sorted(expected.get(key, set())), "got": sorted(got.get(key, set()))})
            for fam in fams:
                families[f"{name}:{fam}"] += 1
    unknown = sorted(set(got) - set(cases))
    result.update({"cases_passed": len(cases) - len(failed), "cases_failed": len(failed),
                   "line_cases_failed": sum(1 for x in failed if not x["case"].endswith("#entry")),
                   "entry_cases_failed": sum(1 for x in failed if x["case"].endswith("#entry")),
                   "unknown_cases": unknown[:20], "unparseable_rows": bad, "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "dutycalc", "__main__.py")):
        details["error"] = f"{PARENT}/dutycalc is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "dutycalc")], check=False)
            subprocess.run(["chmod", "a+rx", PARENT], check=False)
        with open(os.path.join(EXP_DIR, "generation_config.json")) as f:
            names = list(json.load(f)["datasets"])
        passed = True
        for name in names:
            res, fam = check(name)
            details["datasets"][name] = res
            families.update(fam)
            passed &= res["passed"]
            total += res["test_cases"]
            passed_cases += res.get("cases_passed", 0)
            print(f"  {name:11s} {'pass' if res['passed'] else 'FAIL'}  cases {res.get('cases_passed', 0)}/"
                  f"{res['test_cases']}{'  ' + res['error'][:80] if res.get('error') else ''}")
    details["summary"] = {"passed": passed, "test_cases": total, "test_cases_passed": passed_cases,
                          "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print(f"RESULT: {'PASS' if passed else 'FAIL'}  ({passed_cases}/{total} test cases)")


if __name__ == "__main__":
    main()
