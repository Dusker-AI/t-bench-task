#!/usr/bin/env python3
"""Verifier for trade-deduction-cutover.

Runs the agent's package (the uploaded artifact /app/dedcheck) on every deduction batch, the visible one and three
hidden ones, exactly as the instruction states:

    cd /app && python3 -m dedcheck <batch directory> --out <settlement.json>

Test cases:
- every claim: (approved, disputed, reason) must equal the expected settlement;
- selected deal lines of claims, keyed by (claim, deal number): (allowable, applied); a deal line missing from the
  output counts as 0.00 / 0.00;
- every retailer total: (claims, claimed, approved, disputed, written_off).
Reward 1 only if every case of every batch passes and no batch has unreadable entries, unknown claims or conflicting
duplicates. The package runs as the unprivileged user `runner` on a private copy of its input, so it cannot read the
expected results.

Local use: DEDCHECK_PARENT, TD_BATCHES, TD_EXPECTED, TD_LOGS, TD_WORK, TD_RUN_AS ("" = no user switch).
"""
import collections
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

PARENT = os.environ.get("DEDCHECK_PARENT", "/app")
BATCHES = os.environ.get("TD_BATCHES", "/tests/batches")
EXP_DIR = os.environ.get("TD_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("TD_LOGS", "/logs/verifier")
WORK = os.environ.get("TD_WORK", "/tmp/dedcheck_runs")
RUN_AS = os.environ.get("TD_RUN_AS", "runner")
TIMEOUT = 60
BAD = (AttributeError, KeyError, InvalidOperation, ValueError, TypeError)
ZERO_LINE = ("0.00", "0.00")


def nkey(k):
    return re.sub(r"[\s\-]+", "_", str(k).strip().lower())


def norm(d):
    if not isinstance(d, dict):
        raise TypeError("not an object")
    return {nkey(k): v for k, v in d.items()}


def pick(d, *names):
    for n in names:
        if n in d:
            return d[n]
    raise KeyError(names[0])


def amount(raw):
    """A money amount to the cent (half up): numbers or strings, with or without a currency sign or code, or
    thousands separators."""
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"not an amount: {raw!r}")
    text = repr(raw) if isinstance(raw, float) else str(raw)
    text = re.sub(r"(?i)usd|[\s,$]", "", text)
    q = Decimal(text or "0").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{q:.2f}"


def whole(raw):
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"not a whole number: {raw!r}")
    value = Decimal(str(raw).strip())
    if value != value.to_integral_value():
        raise ValueError(f"not a whole number: {raw!r}")
    return str(int(value))


def code(raw):
    text = str(raw).strip().upper()
    if not text:
        raise ValueError("empty reason code")
    return text


def deal_no(raw):
    return re.sub(r"\s+", "", str(raw)).upper()


def entries(raw, id_names):
    """A list of objects, or an object keyed by ID (the key is used when the entry has no ID of its own)."""
    if raw is None:
        return []
    if isinstance(raw, dict):
        out = []
        for k, v in raw.items():
            v = dict(v) if isinstance(v, dict) else v
            if isinstance(v, dict) and not any(nkey(x) in id_names for x in v):
                v[id_names[0]] = k
            out.append(v)
        return out
    if isinstance(raw, list):
        return raw
    raise ValueError("not a list of entries")


def settlement_of(path):
    """(claims, retailer totals, unreadable entries, conflicting case ids) of a settlement file."""
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"claims": data}
    top = norm(data)
    if isinstance(top.get("settlement"), dict) and "claims" not in top:
        top.update(norm(top["settlement"]))
    claims, totals, bad, conflicts = {}, {}, 0, set()
    claim_ids = ("claim_id", "id", "claim", "claim_no", "claim_number")
    deal_ids = ("deal_no", "deal", "deal_number", "deal_id", "deal_ref")
    raw_claims = entries(pick(top, "claims", "settlements", "claim_results", "results"), claim_ids)
    for raw in raw_claims:
        try:
            c = norm(raw)
            cid = str(pick(c, *claim_ids)).strip()
            value = (amount(pick(c, "approved", "approved_amount", "amount_approved")),
                     amount(pick(c, "disputed", "disputed_amount", "amount_disputed")),
                     code(pick(c, "reason", "reason_code", "code")))
            lines = {}
            for rl in entries(c.get("deals") or c.get("deal_lines") or c.get("lines") or [], deal_ids):
                ln = norm(rl)
                key = deal_no(pick(ln, *deal_ids))
                got = (amount(pick(ln, "allowable", "allowable_amount", "allowed")),
                       amount(pick(ln, "applied", "applied_amount", "approved")))
                if key in lines and lines[key] != got:
                    conflicts.add(f"A:{cid}|{key}")
                lines[key] = got
        except BAD:
            bad += 1
            continue
        if cid in claims and claims[cid] != (value, lines):
            conflicts.add(f"C:{cid}")
        claims[cid] = (value, lines)
    raw_totals = top.get("retailers") or top.get("retailer_totals") or top.get("totals") or []
    if isinstance(raw_totals, dict) and any(nkey(k) in ("retailer_id", "retailer") for k in raw_totals):
        raw_totals = [raw_totals]
    for raw in entries(raw_totals, ("retailer_id", "retailer", "id")):
        try:
            r = norm(raw)
            rid = str(pick(r, "retailer_id", "retailer", "id")).strip()
            value = (whole(pick(r, "claims", "claim_count", "count", "number_of_claims")),
                     amount(pick(r, "claimed", "claimed_amount", "total_claimed")),
                     amount(pick(r, "approved", "approved_amount", "total_approved")),
                     amount(pick(r, "disputed", "disputed_amount", "total_disputed")),
                     amount(pick(r, "written_off", "writeoff", "write_off", "written_off_amount",
                                 "total_written_off")))
        except BAD:
            bad += 1
            continue
        if rid in totals and totals[rid] != value:
            conflicts.add(f"R:{rid}")
        totals[rid] = value
    return claims, totals, bad, conflicts


def batch_claim_ids(name):
    root = os.path.join(BATCHES, name)
    with open(os.path.join(root, "batch.json")) as f:
        files = json.load(f)["claim_files"]
    ids = set()
    for path in files:
        with open(os.path.join(root, path), newline="", encoding="utf-8-sig") as f:
            ids.update(r["claim_id"].strip() for r in csv.DictReader(f))
    return ids


def run_package(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "batch")
    shutil.copytree(os.path.join(BATCHES, name), data)
    out = os.path.join(work, "settlement.json")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "dedcheck", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"dedcheck timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"dedcheck exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "dedcheck wrote no output file"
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
        claims, totals, bad, conflicts = settlement_of(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "cases_passed": 0, "cases_failed": len(expected)})
        return result, collections.Counter({f"{name}:unreadable-output": len(expected)})
    failed, families = [], collections.Counter()
    for cid in sorted(expected):
        kind, _, rest = cid.partition(":")
        if kind == "C":
            got = claims[rest][0] if rest in claims else None
            clash = cid in conflicts
        elif kind == "A":
            claim, _, deal = rest.partition("|")
            got = claims[claim][1].get(deal, ZERO_LINE) if claim in claims else None
            clash = cid in conflicts or f"C:{claim}" in conflicts
        else:
            got = totals.get(rest)
            clash = cid in conflicts
        if clash or got != expected[cid]:
            t = tags.get(cid) or ["untagged"]
            failed.append({"case": cid, "case_families": t, "expected": expected[cid],
                           "got": "conflicting entries" if clash else got})
            for fam in t:
                families[f"{name}:{fam}"] += 1
    unknown = sorted(set(claims) - batch_claim_ids(name))
    result.update({"cases_passed": len(expected) - len(failed), "cases_failed": len(failed),
                   "unknown_claims": unknown[:20], "unreadable_entries": bad, "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "dedcheck", "__main__.py")):
        details["error"] = f"{PARENT}/dedcheck is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "dedcheck")], check=False)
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
            extra = ""
            if res.get("error"):
                extra = "  " + res["error"][:80]
            elif res.get("unknown_claims") or res.get("unreadable_entries"):
                extra = f"  unknown claims {len(res['unknown_claims'])}, unreadable entries {res['unreadable_entries']}"
            print(f"  {name:18s} {'pass' if res['passed'] else 'FAIL'}  cases {res.get('cases_passed', 0)}/"
                  f"{res['cases']}{extra}")
    details["summary"] = {"passed": passed, "test_cases": total, "test_cases_passed": passed_cases,
                          "mismatches_by_case_family": dict(families)}
    with open(os.path.join(LOG_DIR, "details.json"), "w") as f:
        json.dump(details, f, indent=1)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as f:
        f.write("1" if passed else "0")
    print(f"RESULT: {'PASS' if passed else 'FAIL'}  ({passed_cases}/{total} test cases)")


if __name__ == "__main__":
    main()
