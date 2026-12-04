#!/usr/bin/env python3
"""Verifier for parcel-rate-cutover.

Runs the agent's rater (the uploaded artifact /app/rater) on every distribution centre's batch, the visible Reno
batch and three hidden ones, exactly as the instruction states:

    cd /app && python3 -m rater --batch <batch directory> --out <charges.csv>

Every package is a test case: its set of charge lines (code, amount) must equal the expected set.
Reward 1 only if every package in every batch passes. The rater runs as the unprivileged user `runner` on a
private copy of its input, so it cannot read the expected charges.

Local use: RATER_PARENT, RATE_BATCHES, RATE_EXPECTED, RATE_LOGS, RATE_WORK, RATE_RUN_AS ("" = no user switch).
"""
import collections
import csv
import json
import os
import shutil
import subprocess
import sys
from decimal import Decimal, InvalidOperation

PARENT = os.environ.get("RATER_PARENT", "/app")
BATCHES = os.environ.get("RATE_BATCHES", "/tests/batches")
EXP_DIR = os.environ.get("RATE_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("RATE_LOGS", "/logs/verifier")
WORK = os.environ.get("RATE_WORK", "/tmp/rate_runs")
RUN_AS = os.environ.get("RATE_RUN_AS", "runner")
TIMEOUT = 60
CENT = Decimal("0.01")


def lines_by_package(path):
    """{"shipment#package": {(code, amount)}}; zero amounts ignored. Lenient on format."""
    out, bad = collections.defaultdict(set), 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader, [])]
        need = ["shipment_id", "package_no", "charge_code", "amount"]
        if not all(h in header for h in need):
            raise ValueError(f"header {header} lacks {need}")
        idx = {h: header.index(h) for h in need}
        for raw in reader:
            if not raw or not "".join(raw).strip():
                continue
            try:
                sid = raw[idx["shipment_id"]].strip()
                pno = str(int(Decimal(raw[idx["package_no"]].strip())))
                code = raw[idx["charge_code"]].strip().upper()
                amount = Decimal(raw[idx["amount"]].strip().replace("$", "").replace(",", "")).quantize(CENT)
            except (IndexError, InvalidOperation, ValueError):
                bad += 1
                continue
            if amount == 0:
                continue
            out[f"{sid}#{pno}"].add((code, str(amount)))
    return out, bad


def run_rater(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "batch")
    shutil.copytree(os.path.join(BATCHES, name), data)
    out = os.path.join(work, "charges.csv")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "rater", "--batch", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"rater timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"rater exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "rater wrote no output file"
    return out, ""


def check(name):
    expected, _ = lines_by_package(os.path.join(EXP_DIR, name, "charges.csv"))
    with open(os.path.join(EXP_DIR, name, "case_tags.json")) as f:
        tags = json.load(f)
    packages = sorted(tags)
    result = {"passed": False, "packages": len(packages)}
    out, error = run_rater(name)
    if error:
        result.update({"error": error, "packages_passed": 0, "packages_failed": len(packages)})
        return result, collections.Counter({f"{name}:rater-failed": len(packages)})
    try:
        got, bad = lines_by_package(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "packages_passed": 0, "packages_failed": len(packages)})
        return result, collections.Counter({f"{name}:unreadable-output": len(packages)})
    failed, families = [], collections.Counter()
    for key in packages:
        if got.get(key, set()) != expected.get(key, set()):
            t = tags.get(key) or ["untagged"]
            failed.append({"package": key, "case_families": t,
                           "expected": sorted(expected.get(key, set())), "got": sorted(got.get(key, set()))})
            for fam in t:
                families[f"{name}:{fam}"] += 1
    unknown = sorted(set(got) - set(packages))
    result.update({"packages_passed": len(packages) - len(failed), "packages_failed": len(failed),
                   "unknown_packages": unknown[:20], "unparseable_rows": bad, "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "rater", "__main__.py")):
        details["error"] = f"{PARENT}/rater is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "rater")], check=False)
            subprocess.run(["chmod", "a+rx", PARENT], check=False)
        with open(os.path.join(EXP_DIR, "generation_config.json")) as f:
            names = list(json.load(f)["datasets"])
        passed = True
        for name in names:
            res, fam = check(name)
            details["datasets"][name] = res
            families.update(fam)
            passed &= res["passed"]
            total += res["packages"]
            passed_cases += res.get("packages_passed", 0)
            print(f"  {name:11s} {'pass' if res['passed'] else 'FAIL'}  packages {res.get('packages_passed', 0)}/{res['packages']}"
                  f"{'  ' + res['error'][:80] if res.get('error') else ''}")
    details["summary"] = {"passed": passed, "test_cases": total, "test_cases_passed": passed_cases,
                          "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print(f"RESULT: {'PASS' if passed else 'FAIL'}  ({passed_cases}/{total} package test cases)")


if __name__ == "__main__":
    main()
