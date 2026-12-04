#!/usr/bin/env python3
"""Verifier for carrier-interconnect-cutover.

Runs the agent's package (the uploaded artifact /app/carrierbill) on every billing period, the visible one and three
hidden ones, exactly as the instruction states:

    cd /app && python3 -m carrierbill <period directory> --out <invoice.json>

Test cases:
- selected calls: (prefix, billed_seconds, charge, surcharge) must equal the expected rating;
- every invoice line, keyed by (destination, band, rate): (calls, minutes, amount);
- every surcharge line, keyed by its rate: (calls, minutes, amount);
- the invoice total.
Reward 1 only if every case of every period passes and no period has unreadable entries, unknown calls or
unexpected non-zero lines. The package runs as the unprivileged user `runner` on a private copy of its input, so it
cannot read the expected results.

Local use: CARRIERBILL_PARENT, CB_PERIODS, CB_EXPECTED, CB_LOGS, CB_WORK, CB_RUN_AS ("" = no user switch).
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

PARENT = os.environ.get("CARRIERBILL_PARENT", "/app")
PERIODS = os.environ.get("CB_PERIODS", "/tests/periods")
EXP_DIR = os.environ.get("CB_EXPECTED", "/tests/expected")
LOG_DIR = os.environ.get("CB_LOGS", "/logs/verifier")
WORK = os.environ.get("CB_WORK", "/tmp/carrierbill_runs")
RUN_AS = os.environ.get("CB_RUN_AS", "runner")
TIMEOUT = 60
BAD = (AttributeError, KeyError, InvalidOperation, ValueError, TypeError)


def nkey(k):
    return re.sub(r"[\s\-]+", "_", str(k).strip().lower())


def norm(d):
    return {nkey(k): v for k, v in d.items()}


def pick(d, *names):
    for n in names:
        if n in d:
            return d[n]
    raise KeyError(names[0])


def amount(raw, places):
    """A money amount or rate, as a string with `places` decimals (half up). Numbers or strings, with or without a
    currency sign, currency code or thousands separators."""
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"not an amount: {raw!r}")
    if isinstance(raw, dict):
        return amount(sum((Decimal(amount(v, places)) for v in raw.values()), Decimal(0)), places)
    if isinstance(raw, list):
        vals = [x.get("amount", x.get("surcharge", 0)) if isinstance(x, dict) else x for x in raw]
        return amount(sum((Decimal(amount(v, places)) for v in vals), Decimal(0)), places)
    text = repr(raw) if isinstance(raw, float) else str(raw)
    text = re.sub(r"(?i)usd|eur|gbp|[\s,$£€]", "", text)
    q = Decimal(text or "0").quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return f"{q:.{places}f}"


def whole(raw):
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"not a whole number: {raw!r}")
    value = Decimal(str(raw).strip())
    if value != value.to_integral_value():
        raise ValueError(f"not a whole number: {raw!r}")
    return str(int(value))


def code(raw):
    return "" if raw is None else re.sub(r"\D", "", str(raw))


def band(raw):
    t = re.sub(r"[^a-z]", "", str(raw).lower())
    return {"peak": "PEAK", "offpeak": "OFFPEAK"}.get(t, t.upper())


def dest(raw):
    t = str(raw).replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip().casefold()


def invoice_of(path):
    """(calls, lines, surcharge lines, total, unreadable entries, conflicting keys) of an invoice file."""
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("the invoice is not a JSON object")
    top = norm(data)
    if isinstance(top.get("invoice"), dict) and "lines" not in top:
        top.update(norm(top["invoice"]))
    calls, lines, extras, bad, conflicts = {}, {}, {}, 0, set()

    def put(store, key, value, cid):
        if key in store and store[key] != value:
            conflicts.add(cid)
        store[key] = value

    for raw in pick(top, "calls", "rated_calls", "cdrs") or []:
        try:
            c = norm(raw)
            cid = str(pick(c, "call_id", "id", "cdr_id")).strip()
            sur = c.get("surcharge", c.get("surcharges", 0))
            value = (code(pick(c, "prefix", "code", "matched_prefix", "deck_prefix", "destination_code")),
                     whole(pick(c, "billed_seconds", "billed_duration", "billed_secs", "billed")),
                     amount(pick(c, "charge", "amount", "cost"), 4), amount(sur if sur not in (None, "") else 0, 4))
        except BAD:
            bad += 1
            continue
        put(calls, cid, value, f"C:{cid}")
    for raw in pick(top, "lines", "invoice_lines") or []:
        try:
            ln = norm(raw)
            key = (dest(pick(ln, "destination", "destination_name", "name")),
                   band(pick(ln, "band", "time_band", "period")), amount(pick(ln, "rate", "rate_per_minute"), 4))
            value = (whole(pick(ln, "calls", "call_count", "count")), amount(pick(ln, "minutes", "billed_minutes"), 2),
                     amount(pick(ln, "amount", "charge", "total"), 2))
        except BAD:
            bad += 1
            continue
        put(lines, key, value, f"L:{key}")
    for raw in top.get("surcharges") or top.get("surcharge_lines") or []:
        try:
            s = norm(raw)
            key = amount(pick(s, "rate", "rate_per_minute"), 4)
            value = (whole(pick(s, "calls", "call_count", "count")), amount(pick(s, "minutes", "billed_minutes"), 2),
                     amount(pick(s, "amount", "charge", "total"), 2))
        except BAD:
            bad += 1
            continue
        put(extras, key, value, f"S:{key}")
    total = amount(pick(top, "total", "invoice_total", "total_amount", "amount_due"), 2)
    return calls, lines, extras, total, bad, conflicts


def period_call_ids(name):
    root = os.path.join(PERIODS, name)
    with open(os.path.join(root, "period.json")) as f:
        files = json.load(f)["cdr_files"]
    ids = set()
    for path in files:
        with open(os.path.join(root, path), newline="", encoding="utf-8-sig") as f:
            ids.update(r["call_id"].strip() for r in csv.DictReader(f))
    return ids


def run_package(name):
    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    data = os.path.join(work, "period")
    shutil.copytree(os.path.join(PERIODS, name), data)
    out = os.path.join(work, "invoice.json")
    kwargs = {}
    if RUN_AS:
        subprocess.run(["chown", "-R", f"{RUN_AS}:{RUN_AS}", work], check=True)
        kwargs = {"user": RUN_AS, "group": RUN_AS}
    env = {"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": work, "LANG": "C.UTF-8", "TZ": "UTC"}
    try:
        proc = subprocess.run([sys.executable, "-m", "carrierbill", data, "--out", out], cwd=PARENT,
                              capture_output=True, text=True, timeout=TIMEOUT, env=env, **kwargs)
    except subprocess.TimeoutExpired:
        return None, f"carrierbill timed out after {TIMEOUT}s"
    if proc.returncode != 0:
        return None, f"carrierbill exited {proc.returncode}: {proc.stderr[-1500:]}"
    if not os.path.exists(out):
        return None, "carrierbill wrote no output file"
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
        calls, lines, extras, total, bad, conflicts = invoice_of(out)
    except Exception as exc:  # noqa: BLE001
        result.update({"error": f"unreadable output: {exc}", "cases_passed": 0, "cases_failed": len(expected)})
        return result, collections.Counter({f"{name}:unreadable-output": len(expected)})
    failed, families = [], collections.Counter()
    exp_lines, exp_extras = set(), set()
    for cid in sorted(expected):
        kind, _, rest = cid.partition(":")
        if kind == "C":
            got, clash = calls.get(rest), f"C:{rest}"
        elif kind == "L":
            d, b, r = rest.rsplit("|", 2)
            key = (dest(d), b, r)
            exp_lines.add(key)
            got, clash = lines.get(key), f"L:{key}"
        elif kind == "S":
            key = rest.rsplit("|", 1)[1]
            exp_extras.add(key)
            got, clash = extras.get(key), f"S:{key}"
        else:
            got, clash = (total,), None
        if clash in conflicts or got != expected[cid]:
            t = tags.get(cid) or ["untagged"]
            failed.append({"case": cid, "case_families": t, "expected": expected[cid],
                           "got": "conflicting entries" if clash in conflicts else got})
            for fam in t:
                families[f"{name}:{fam}"] += 1
    unknown = sorted(set(calls) - period_call_ids(name))
    unexpected = sorted([f"{k}" for k, v in lines.items() if k not in exp_lines and (v[0] != "0" or v[2] != "0.00")]
                        + [f"surcharge {k}" for k, v in extras.items() if k not in exp_extras and v[2] != "0.00"])
    result.update({"cases_passed": len(expected) - len(failed), "cases_failed": len(failed),
                   "unknown_calls": unknown[:20], "unexpected_lines": unexpected[:40], "unreadable_entries": bad,
                   "failures": failed[:80]})
    result["passed"] = not failed and not unknown and not unexpected and not bad
    return result, families


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    details = {"datasets": {}}
    families = collections.Counter()
    total = passed_cases = 0
    if not os.path.isfile(os.path.join(PARENT, "carrierbill", "__main__.py")):
        details["error"] = f"{PARENT}/carrierbill is missing or has no __main__.py"
        passed = False
    else:
        if RUN_AS:
            subprocess.run(["chmod", "-R", "a+rX", os.path.join(PARENT, "carrierbill")], check=False)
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
            elif res.get("unexpected_lines") or res.get("unknown_calls") or res.get("unreadable_entries"):
                extra = (f"  unexpected lines {len(res['unexpected_lines'])}, unknown calls "
                         f"{len(res['unknown_calls'])}, unreadable entries {res['unreadable_entries']}")
            print(f"  {name:20s} {'pass' if res['passed'] else 'FAIL'}  cases {res.get('cases_passed', 0)}/"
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
