#!/usr/bin/env python3
"""Verifier for pbm-claims-cutover.

Runs the agent's package (the uploaded artifact /app/rxaudit) on every pharmacy's batch, the visible Bellwether
batch and three hidden ones, exactly as the instruction states:

    cd /app && python3 -m rxaudit <batch directory> --out <results.csv>

Every claim is a test case: its (ingredient_cost, dispensing_fee, deductible, copay, plan_paid, reject_code) must
equal the expected result. Reward 1 only if every claim of every batch passes. The package runs as the unprivileged
user `runner` on a private copy of its input, so it cannot read the expected results.

Local use: RXAUDIT_PARENT, AUDIT_BATCHES, AUDIT_EXPECTED, AUDIT_LOGS, AUDIT_WORK, AUDIT_RUN_AS ("" = no user switch).
"""
import collections
import csv
import json
import os
import shutil
import subprocess
import sys
from decimal import Decimal, InvalidOperation

PARENT = os.environ.get("RXAUDIT_PARENT", "/app")
BATCHES = os.environ.get("AUDIT_BATCHES", "/tests/batches")
EXP_DIR = os.environ.get("AUDIT_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("AUDIT_LOGS", "/logs/verifier")
WORK = os.environ.get("AUDIT_WORK", "/tmp/audit_runs")
RUN_AS = os.environ.get("AUDIT_RUN_AS", "runner")
TIMEOUT = 60
CENT = Decimal("0.01")
AMOUNTS = ["ingredient_cost", "dispensing_fee", "deductible", "copay", "plan_paid"]
NO_REJECT = {"", "0", "NONE", "NULL", "N/A", "NA", "-", "PAID"}


def reject_code(raw):
    code = raw.strip().upper()
    if code.isdigit():
        code = str(int(code))
    return "" if code in NO_REJECT else code


def amount(raw):
    raw = raw.strip().replace("$", "").replace(",", "")
    return str((Decimal(raw) if raw else Decimal(0)).quantize(CENT))


def results_by_claim(path):
    """{claim_id: (amounts..., reject_code)}; lenient on format. Returns (results, unparseable rows, conflicts)."""
    out, bad, conflicts = {}, 0, set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader, [])]
        need = ["claim_id"] + AMOUNTS + ["reject_code"]
        if not all(h in header for h in need):
            raise ValueError(f"header {header} lacks {need}")
        idx = {h: header.index(h) for h in need}
        for raw in reader:
            if not raw or not "".join(raw).strip():
                continue
            try:
                cid = raw[idx["claim_id"]].strip()
                value = tuple(amount(raw[idx[a]]) for a in AMOUNTS) + (reject_code(raw[idx["reject_code"]]),)
            except (IndexError, InvalidOperation, ValueError):
                bad += 1
                continue
            if cid in out and out[cid] != value:
                conflicts.add(cid)
            out[cid] = value
    return out, bad, conflicts


def run_package(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "batch")
    shutil.copytree(os.path.join(BATCHES, name), data)
    out = os.path.join(work, "results.csv")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "rxaudit", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"rxaudit timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"rxaudit exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "rxaudit wrote no output file"
    return out, ""


def check(name):
    expected, _, _ = results_by_claim(os.path.join(EXP_DIR, name, "results.csv"))
    with open(os.path.join(EXP_DIR, name, "case_tags.json")) as f:
        tags = json.load(f)
    claims = sorted(expected)
    result = {"passed": False, "claims": len(claims)}
    out, error = run_package(name)
    if error:
        result.update({"error": error, "claims_passed": 0, "claims_failed": len(claims)})
        return result, collections.Counter({f"{name}:package-failed": len(claims)})
    try:
        got, bad, conflicts = results_by_claim(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "claims_passed": 0, "claims_failed": len(claims)})
        return result, collections.Counter({f"{name}:unreadable-output": len(claims)})
    failed, families = [], collections.Counter()
    for cid in claims:
        if cid in conflicts or got.get(cid) != expected[cid]:
            t = tags.get(cid) or ["untagged"]
            failed.append({"claim": cid, "case_families": t, "expected": expected[cid],
                           "got": "conflicting rows" if cid in conflicts else got.get(cid)})
            for fam in t:
                families[f"{name}:{fam}"] += 1
    unknown = sorted(set(got) - set(claims))
    result.update({"claims_passed": len(claims) - len(failed), "claims_failed": len(failed),
                   "unknown_claims": unknown[:20], "unparseable_rows": bad, "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "rxaudit", "__main__.py")):
        details["error"] = f"{PARENT}/rxaudit is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "rxaudit")], check=False)
            subprocess.run(["chmod", "a+rx", PARENT], check=False)
        with open(os.path.join(EXP_DIR, "generation_config.json")) as f:
            names = list(json.load(f)["datasets"])
        passed = True
        for name in names:
            res, fam = check(name)
            details["datasets"][name] = res
            families.update(fam)
            passed &= res["passed"]
            total += res["claims"]
            passed_cases += res.get("claims_passed", 0)
            print(f"  {name:19s} {'pass' if res['passed'] else 'FAIL'}  claims {res.get('claims_passed', 0)}/"
                  f"{res['claims']}{'  ' + res['error'][:80] if res.get('error') else ''}")
    details["summary"] = {"passed": passed, "test_cases": total, "test_cases_passed": passed_cases,
                          "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print(f"RESULT: {'PASS' if passed else 'FAIL'}  ({passed_cases}/{total} claim test cases)")


if __name__ == "__main__":
    main()
