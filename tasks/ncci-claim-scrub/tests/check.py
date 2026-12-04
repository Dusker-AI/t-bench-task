#!/usr/bin/env python3
"""Verifier for ncci-claim-scrub.

Runs the agent's editor (the uploaded artifact /app/editor) on every regional batch of the cycle,
the visible Chicago batch and three hidden ones, exactly as the instruction states:

    cd /app && python3 -m editor --data <cycle directory> --out <decisions.csv>

Each output must contain every batch line once, with the expected decision and, on DENY rows, the
expected edit code. Reward 1 only if every batch passes. The editor runs as the unprivileged user
`runner` on a private copy of its input, so it cannot read the expected decisions or other batches.

Local use: EDITOR_PARENT, SCRUB_BATCHES, SCRUB_EXPECTED, SCRUB_LOGS, SCRUB_WORK, SCRUB_RUN_AS ("" = no user switch).
"""
import collections
import csv
import json
import os
import shutil
import subprocess
import sys

EDITOR_PARENT = os.environ.get("EDITOR_PARENT", "/app")
BATCHES = os.environ.get("SCRUB_BATCHES", "/tests/batches")
EXP_DIR = os.environ.get("SCRUB_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("SCRUB_LOGS", "/logs/verifier")
WORK = os.environ.get("SCRUB_WORK", "/tmp/scrub_runs")
RUN_AS = os.environ.get("SCRUB_RUN_AS", "runner")
TIMEOUT = 60


def read_decisions(path):
    """Accept reordered rows and columns, case differences, whitespace, BOM and extra columns."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader, [])]
        need = ["claim_id", "line_no", "decision", "edit_code"]
        if not all(h in header for h in need):
            raise ValueError(f"expected columns {need}, got {header}")
        idx = {h: header.index(h) for h in need}
        rows, dup, bad = {}, 0, 0
        for raw in reader:
            if not raw or not "".join(raw).strip():
                continue
            try:
                cid = raw[idx["claim_id"]].strip()
                no = int(raw[idx["line_no"]].strip())
                dec = raw[idx["decision"]].strip().upper()
                code = raw[idx["edit_code"]].strip().upper()
            except (ValueError, IndexError):
                bad += 1
                continue
            key = (cid, no)
            if key in rows:
                dup += 1
            rows[key] = (dec, code)
        return rows, dup, bad


def run_editor(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "data")
    shutil.copytree(os.path.join(BATCHES, name), data)
    out = os.path.join(work, "decisions.csv")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8"}
    try:
        proc = subprocess.run([sys.executable, "-m", "editor", "--data", data, "--out", out], cwd=EDITOR_PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"editor timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"editor exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "editor wrote no output file"
    return out, ""


def check(name):
    with open(os.path.join(EXP_DIR, name, "edit_decisions.csv"), newline="") as f:
        expected = {(r["claim_id"], int(r["line_no"])): (r["decision"], r["edit_code"]) for r in csv.DictReader(f)}
    with open(os.path.join(EXP_DIR, name, "case_tags.json")) as f:
        tags = json.load(f)
    result = {"passed": False, "expected_rows": len(expected)}
    out, error = run_editor(name)
    if error:
        result["error"] = error
        return result, collections.Counter({f"{name}:editor-failed": 1})
    try:
        got, dup, bad = read_decisions(out)
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"unreadable output: {exc}"
        return result, collections.Counter({f"{name}:unreadable-output": 1})
    missing = [k for k in expected if k not in got]
    extra = [k for k in got if k not in expected]
    wrong = [k for k in expected if k in got and got[k] != expected[k]]
    families = collections.Counter()
    for k in missing + wrong:
        families[f"{name}:{tags.get(f'{k[0]}|{k[1]}', 'untagged').split()[-1]}"] += 1
    result.update({"rows_read": len(got), "missing_rows": len(missing), "extra_rows": len(extra),
                   "duplicate_rows": dup, "unparseable_rows": bad, "mismatched_rows": len(wrong),
                   "mismatches": [{"claim_id": k[0], "line_no": k[1], "expected": expected[k], "got": got.get(k),
                                   "case": tags.get(f"{k[0]}|{k[1]}", "")} for k in (missing + wrong)[:60]]})
    result["passed"] = not (missing or extra or wrong or dup or bad)
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    if not os.path.isfile(os.path.join(EDITOR_PARENT, "editor", "__main__.py")):
        details["error"] = f"{EDITOR_PARENT}/editor is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(EDITOR_PARENT, "editor")], check=False)
            subprocess.run(["chmod", "a+rx", EDITOR_PARENT], check=False)
        with open(os.path.join(EXP_DIR, "generation_config.json")) as f:
            names = list(json.load(f)["datasets"])
        passed = True
        for name in names:
            res, fam = check(name)
            details["datasets"][name] = res
            families.update(fam)
            passed &= res["passed"]
            print(f"  {name:12s} {'pass' if res['passed'] else 'FAIL'}"
                  f"{'' if res['passed'] else ' ' + (res.get('error') or str(res.get('mismatched_rows', '')) + ' mismatched')}")
    details["summary"] = {"passed": passed, "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print("RESULT:", "PASS" if passed else "FAIL")


if __name__ == "__main__":
    main()
