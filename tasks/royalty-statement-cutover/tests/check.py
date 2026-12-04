#!/usr/bin/env python3
"""Verifier for royalty-statement-cutover.

Runs the agent's package (the uploaded artifact /app/royalties) on every catalog's period, the visible main US
catalog and three hidden ones, exactly as the instruction states:

    cd /app && python3 -m royalties <period directory> --out <statements.json>

Test cases:
- every writer's statement: (earnings, recoupment, withholding, payable, carried_forward) must equal the expected
  statement;
- selected share lines: a writer's royalty on one income line (a line missing from the output counts as 0.00).
Reward 1 only if every case of every period passes. The package runs as the unprivileged user `runner` on a private
copy of its input, so it cannot read the expected results.

Local use: ROYALTIES_PARENT, RC_PERIODS, RC_EXPECTED, RC_LOGS, RC_WORK, RC_RUN_AS ("" = no user switch).
"""
import collections
import json
import os
import shutil
import subprocess
import sys
from decimal import Decimal, InvalidOperation

PARENT = os.environ.get("ROYALTIES_PARENT", "/app")
PERIODS = os.environ.get("RC_PERIODS", "/tests/periods")
EXP_DIR = os.environ.get("RC_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("RC_LOGS", "/logs/verifier")
WORK = os.environ.get("RC_WORK", "/tmp/royalty_runs")
RUN_AS = os.environ.get("RC_RUN_AS", "runner")
TIMEOUT = 60
CENT = Decimal("0.01")
FIELDS = ["earnings", "recoupment", "withholding", "payable", "carried_forward"]


def key(k):
    return str(k).strip().lower().replace(" ", "_").replace("-", "_")


def amount(raw):
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"not an amount: {raw!r}")
    text = str(raw).strip().replace("$", "").replace(",", "").replace("USD", "").strip()
    return str((Decimal(text) if text else Decimal(0)).quantize(CENT))


def ipi(raw):
    text = str(raw).strip()
    return text.zfill(11) if text.isdigit() else text


def pick(d, *names):
    for n in names:
        if n in d:
            return d[n]
    raise KeyError(names[0])


def statements_of(path):
    """({writer: (5 amounts)}, {(writer, line): royalty}, unreadable entries, conflicting case ids)."""
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = pick({key(k): v for k, v in data.items()}, "statements")
    if not isinstance(data, list):
        raise ValueError("no list of statements")
    stmts, lines, bad, conflicts = {}, {}, 0, set()
    for raw in data:
        try:
            s = {key(k): v for k, v in raw.items()}
            who = ipi(pick(s, "writer_ipi", "ipi", "writer"))
            value = tuple(amount(pick(s, f)) for f in FIELDS)
        except (AttributeError, KeyError, InvalidOperation, ValueError, TypeError):
            bad += 1
            continue
        if who in stmts and stmts[who] != value:
            conflicts.add(f"W:{who}")
        stmts[who] = value
        for ln in s.get("lines") or []:
            try:
                ln = {key(k): v for k, v in ln.items()}
                lk, roy = (who, str(pick(ln, "line_id", "line")).strip()), amount(pick(ln, "royalty", "amount"))
            except (AttributeError, KeyError, InvalidOperation, ValueError, TypeError):
                bad += 1
                continue
            if lk in lines and lines[lk] != roy:
                conflicts.add(f"L:{lk[0]}:{lk[1]}")
            lines[lk] = roy
    return stmts, lines, bad, conflicts


def run_package(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "period")
    shutil.copytree(os.path.join(PERIODS, name), data)
    out = os.path.join(work, "statements.json")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "royalties", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"royalties timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"royalties exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "royalties wrote no output file"
    return out, ""


def check(name):
    with open(os.path.join(EXP_DIR, name, "cases.json")) as f:
        expected = {k: tuple(v) for k, v in json.load(f).items()}
    with open(os.path.join(EXP_DIR, name, "case_tags.json")) as f:
        tags = json.load(f)
    result = {"passed": False, "cases": len(expected)}
    out, error = run_package(name)
    if error:
        result.update({"error": error, "cases_passed": 0, "cases_failed": len(expected)})
        return result, collections.Counter({f"{name}:package-failed": len(expected)})
    try:
        stmts, lines, bad, conflicts = statements_of(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "cases_passed": 0, "cases_failed": len(expected)})
        return result, collections.Counter({f"{name}:unreadable-output": len(expected)})
    failed, families = [], collections.Counter()
    for cid in sorted(expected):
        kind, who, *rest = cid.split(":")
        got = stmts.get(who) if kind == "W" else (lines.get((who, rest[0]), "0.00"),)
        if cid in conflicts or got != expected[cid]:
            t = tags.get(cid) or ["untagged"]
            failed.append({"case": cid, "case_families": t, "expected": expected[cid],
                           "got": "conflicting entries" if cid in conflicts else got})
            for fam in t:
                families[f"{name}:{fam}"] += 1
    writers = {c.split(":")[1] for c in expected if c.startswith("W:")}
    unknown = sorted(set(stmts) - writers)
    result.update({"cases_passed": len(expected) - len(failed), "cases_failed": len(failed),
                   "unknown_writers": unknown[:20], "unreadable_entries": bad, "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "royalties", "__main__.py")):
        details["error"] = f"{PARENT}/royalties is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "royalties")], check=False)
            subprocess.run(["chmod", "a+rx", PARENT], check=False)
        with open(os.path.join(EXP_DIR, "generation_config.json")) as f:
            names = list(json.load(f)["datasets"])
        passed = True
        for name in names:
            res, fam = check(name)
            details["datasets"][name] = res
            families.update(fam)
            passed &= res["passed"]
            total += res["cases"]
            passed_cases += res.get("cases_passed", 0)
            print(f"  {name:16s} {'pass' if res['passed'] else 'FAIL'}  cases {res.get('cases_passed', 0)}/"
                  f"{res['cases']}{'  ' + res['error'][:80] if res.get('error') else ''}")
    details["summary"] = {"passed": passed, "test_cases": total, "test_cases_passed": passed_cases,
                          "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print(f"RESULT: {'PASS' if passed else 'FAIL'}  ({passed_cases}/{total} test cases)")


if __name__ == "__main__":
    main()
