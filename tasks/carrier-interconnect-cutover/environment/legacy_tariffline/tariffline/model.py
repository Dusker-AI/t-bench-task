"""Reference model for carrier-interconnect-cutover: NGT-BIL-2026 documents + TariffLine 6 behaviour.

compute(d, flags) returns the invoice of one billing period (the file of NGT-BIL-2026 section 3).
- no flags                -> the correct replacement (must equal solution/carrierbill);
- LEGACY flags            -> TariffLine 6 as deployed (profile NORTHGATE-2026); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date TariffLine 6 guide or a
                             natural reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction). The documents' tables are read from reference.json next to this file.
"""
import csv
import json
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction as F

LEGACY = {  # TariffLine 6's NORTHGATE-2026 profile was last updated in March 2026
    "P1_stated_dates": "every notified rate applies from the date the notification states (Agreement 3.4: an "
                       "increase takes effect no earlier than seven days after the notification date)",
    "P2_2024_terms": "billing increments and minimum charge of the 2024 standard terms for every call: MOBILE 30/6 "
                     "and USD 0.0050 (Amendment 1 s.2: MOBILE 60/60 from 2026-11-09; Amendment 2: USD 0.0065 from "
                     "2026-10-01)",
    "P3_neo_2026": "NEO surcharge USD 0.0120 per minute for every call (Surcharge Schedule Amendment 1: USD 0.0185 "
                   "from 2026-11-16)",
}
GUIDE = {  # what the TariffLine 6 guide says the system does (it doesn't)
    "S1_longest_prefix": "every deck prefix can be matched, however long (system: only the first seven digits of the "
                         "dialled number are matched, so longer deck prefixes are never used)",
    "S2_zero_not_billed": "calls of zero seconds are not billed (system: billed as one first increment)",
    "S3_invoice_rounding": "call charges accumulated unrounded and rounded to the cent at invoice level (system: each "
                           "call's charge rounded half up to four decimals, each invoice line to the cent)",
    "S4_trunk_zero_removed": "a trunk 0 after the country code is removed (system: kept, so 44 0 7... is matched as "
                             "written)",
    "S5_end_band": "a call is rated in the time band in which it ends (system: the band in which it starts)",
}
OTHER = {  # natural readings that differ from the documents or the deployed system
    "S3_half_even": "charges rounded half to even",
    "S4_011_kept": "a leading 011 (North American international prefix) is not removed, so the call is unmatched",
    "D1_decrease_notice": "the seven-day notice applied to decreases as well (Agreement 3.4: a decrease takes effect "
                          "on its stated date)",
    "D2_increment_by_period": "Amendment 1's MOBILE 60/60 applied to every call of a billing period that includes "
                              "2026-11-09 (it applies to calls from 2026-11-09)",
    "D3_a2_replaces_a1": "Amendment 2 read as replacing all of Amendment 1, so MOBILE stays 30/6 (it replaces only "
                         "section 3)",
    "D4_blank_origin_exempt": "calls without an origin country are not surcharged (Surcharge Schedule 1.3: treated "
                              "as originating outside the EEA)",
    "D5_neo_by_period": "Surcharge Schedule Amendment 1's USD 0.0185 applied to every call of a billing period that "
                        "includes 2026-11-16 (it applies to calls from 2026-11-16)",
    "D6_no_holidays": "billing holidays rated like other days (Billing Calendar: off-peak all day)",
    "D7_fx_period_end": "FX at the rate for the last business day of the billing month (FX Policy 3: of the month "
                        "before)",
    "D8_notice_by_destination": "a rate notification applied to every code of the destinations it lists (Agreement "
                                "3.3: it amends only the codes it lists)",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
MATCH_DIGITS = 7                    # TariffLine 6 reads only the first seven digits of a dialled number for matching
CALL_FIELDS = ["prefix", "billed_seconds", "charge", "surcharge"]
LINE_FIELDS = ["calls", "minutes", "amount"]

_REF = {}


def ref():
    if not _REF:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference.json")) as f:
            _REF.update(json.load(f))
    return _REF


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def iso(s):
    return date.fromisoformat(s.strip()[:10])


def digits(s):
    return "".join(ch for ch in (s or "") if ch.isdigit())


def parse_time(s):
    t = datetime.fromisoformat(s.strip().replace(" ", "T").replace("Z", "+00:00"))
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def parse_duration(s):
    x = F((s or "0").strip() or "0")
    return max(0, -(-x.numerator // x.denominator))


def load(pdir):
    with open(os.path.join(pdir, "period.json")) as f:
        meta = json.load(f)
    with open(os.path.join(pdir, "customer.json")) as f:
        customer = json.load(f)
    calls = []
    for path in meta["cdr_files"]:
        calls += read_csv(os.path.join(pdir, path))
    return {"meta": meta, "customer": customer, "deck": read_csv(os.path.join(pdir, "deck.csv")),
            "notes": read_csv(os.path.join(pdir, "notifications.csv")), "calls": calls}


def rnd(x, places, half_even=False):
    """Round a Fraction to `places` decimals, half up (or half to even), symmetric for negatives."""
    if x < 0:
        return -rnd(-x, places, half_even)
    n = x * 10 ** places
    whole, rem = divmod(n.numerator, n.denominator)
    twice = 2 * rem
    if twice > n.denominator or (twice == n.denominator and (not half_even or whole % 2 == 1)):
        whole += 1
    return F(whole, 10 ** places)


def fmt(x, places):
    n = x * 10 ** places
    assert n.denominator == 1, x
    v = int(n)
    return f"{'-' if v < 0 else ''}{abs(v) // 10 ** places}.{abs(v) % 10 ** places:0{places}d}"


# ---- reading: numbers and the deck ---------------------------------------------------------------------------
def normalise(raw, f):
    num = digits(raw)
    if num.startswith("00"):
        num = num[2:]
    elif num.startswith("011") and "S4_011_kept" not in f:
        num = num[3:]
    if "S4_trunk_zero_removed" in f:
        cc = next((c for c in sorted(ref()["country_codes"], key=len, reverse=True) if num.startswith(c)), None)
        if cc and num[len(cc):len(cc) + 1] == "0":
            num = cc + num[len(cc) + 1:]
    return num


def deck_index(d):
    rows = {}
    for r in d["deck"]:
        p = digits(r["prefix"])
        if p and p not in rows:           # a code listed twice: the first row counts
            rows[p] = r
    return rows


def match(number, rows, f):
    key = number if "S1_longest_prefix" in f else number[:MATCH_DIGITS]
    for n in range(len(key), 0, -1):
        if key[:n] in rows:
            return key[:n]
    return None


# ---- documents: rates, notice, bands, increments, minimum, surcharge, FX ----------------------------------------
def rate_on(entries, day):
    best = None
    for eff, seq, rate in entries:
        if eff <= day and (best is None or (eff, seq) >= best[:2]):
            best = (eff, seq, rate)
    return best[2]


def schedules(d, rows, f):
    """(code, band) -> [(effective date, sequence, rate)]: the deck rate, then each notified rate."""
    sched = {}
    for p, r in rows.items():
        sched[(p, "PEAK")] = [(date.min, -1, F(r["rate_peak"]))]
        sched[(p, "OFFPEAK")] = [(date.min, -1, F(r["rate_offpeak"]))]
    notice = timedelta(days=ref()["notice_days"])
    order = sorted(range(len(d["notes"])), key=lambda i: (iso(d["notes"][i]["effective_date"]),
                                                          iso(d["notes"][i]["notified_date"]), i))
    for seq, i in enumerate(order):
        n = d["notes"][i]
        p = digits(n["prefix"])
        if p not in rows:
            continue
        targets = [p]
        if "D8_notice_by_destination" in f:
            targets = [q for q in rows if rows[q]["destination"].strip() == rows[p]["destination"].strip()]
        stated, notified = iso(n["effective_date"]), iso(n["notified_date"])
        for q in targets:
            for band, col in (("PEAK", "rate_peak"), ("OFFPEAK", "rate_offpeak")):
                new = F(n[col])
                old = rate_on(sched[(q, band)], stated - timedelta(days=1))
                if "P1_stated_dates" in f:
                    eff = stated
                elif new > old or "D1_decrease_notice" in f:
                    eff = max(stated, notified + notice)
                else:
                    eff = stated
                sched[(q, band)].append((eff, seq, new))
    return sched


def band_of(t, f):
    hol = set(ref()["holidays"])
    if (t.date().isoformat() in hol and "D6_no_holidays" not in f) or t.weekday() >= 5:
        return "OFFPEAK"
    start, end = ref()["peak"]
    return "PEAK" if start <= t.hour < end else "OFFPEAK"


def increment(cls, t, d, f):
    r = ref()
    if cls not in r["increments_2024"]:
        raise ValueError(f"unknown destination class {cls!r}")
    if cls == "MOBILE" and "P2_2024_terms" not in f and "D3_a2_replaces_a1" not in f:
        start = iso(r["a1_mobile_from"])
        if "D2_increment_by_period" in f:
            if iso(d["meta"]["period_end"]) >= start:
                return r["a1_mobile_increment"]
        elif t.date() >= start:
            return r["a1_mobile_increment"]
    return r["increments_2024"][cls]


def billed_seconds(duration, inc, f):
    first, step = inc
    if duration <= 0:
        if "S2_zero_not_billed" in f:
            return 0
        duration = 1
    if duration <= first:
        return first
    return first + -(-(duration - first) // step) * step


def minimum(t, f):
    r = ref()
    if "P2_2024_terms" in f or t.date() < iso(r["minimum_from"]):
        return F(r["minimum_2024"])
    return F(r["minimum_a2"])


def neo_rate(t, d, f):
    r = ref()
    if t.date() < iso(r["neo_from"]):
        return None
    if "P3_neo_2026" in f:
        return F(r["neo_2026"])
    if "D5_neo_by_period" in f:
        later = iso(d["meta"]["period_end"]) >= iso(r["neo_a1_from"])
    else:
        later = t.date() >= iso(r["neo_a1_from"])
    return F(r["neo_a1"] if later else r["neo_2026"])


def fx_rate(d, f):
    cur = d["customer"]["invoice_currency"].strip().upper()
    if cur == "USD":
        return None
    y, m = (int(x) for x in d["meta"]["billing_month"].split("-"))
    if "D7_fx_period_end" not in f:
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    month = f"{y:04d}-{m:02d}"
    days = sorted(k for k in ref()["fx"] if k.startswith(month) and k.endswith("|" + cur))
    if not days:
        raise ValueError(f"no {cur} rate for {month}")
    return F(ref()["fx"][days[-1]])


# ---- rating -----------------------------------------------------------------------------------------------------
def compute(d, flags=()):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    exact, he = "S3_invoice_rounding" in f, "S3_half_even" in f
    rows = deck_index(d)
    sched = schedules(d, rows, f)
    fx = fx_rate(d, f)

    def conv(x):
        return x if fx is None else rnd(x * fx, 4)

    eea = set(ref()["eea"])
    out_calls = []
    lines = defaultdict(lambda: [0, 0, F(0)])          # (destination, band, rate) -> calls, seconds, charges
    extra = defaultdict(lambda: [0, 0, F(0)])          # (code, rate) -> calls, seconds, surcharges
    grand = F(0)
    for c in d["calls"]:
        t, dur = parse_time(c["start_time"]), parse_duration(c["duration"])
        p = match(normalise(c["b_number"], f), rows, f)
        if p is None:
            out_calls.append({"call_id": c["call_id"], "prefix": None, "destination": None, "band": None,
                              "billed_seconds": 0, "charge": "0.0000", "surcharge": "0.0000"})
            continue
        row = rows[p]
        cls = row["class"].strip().upper()
        band = band_of(t + timedelta(seconds=dur) if "S5_end_band" in f else t, f)
        rate = conv(rate_on(sched[(p, band)], t.date()))
        secs = billed_seconds(dur, increment(cls, t, d, f), f)
        charge = secs * rate / 60
        if not exact:
            charge = rnd(charge, 4, he)
        if secs:
            charge = max(charge, conv(minimum(t, f)))
            entry = lines[(row["destination"].strip(), band, rate)]
            entry[0], entry[1], entry[2] = entry[0] + 1, entry[1] + secs, entry[2] + charge
        surcharge = F(0)
        neo = neo_rate(t, d, f)
        origin = (c.get("origin_country") or "").strip().upper()
        if (secs and neo is not None and cls == "MOBILE" and row["country"].strip().upper() in eea
                and origin not in eea and not (origin == "" and "D4_blank_origin_exempt" in f)):
            nr = conv(neo)
            surcharge = secs * nr / 60
            if not exact:
                surcharge = rnd(surcharge, 4, he)
            entry = extra[("NEO", nr)]
            entry[0], entry[1], entry[2] = entry[0] + 1, entry[1] + secs, entry[2] + surcharge
        grand += charge + surcharge
        out_calls.append({"call_id": c["call_id"], "prefix": p, "destination": row["destination"].strip(),
                          "band": band, "billed_seconds": secs, "charge": fmt(rnd(charge, 4), 4),
                          "surcharge": fmt(rnd(surcharge, 4), 4)})
    total = F(0)
    out_lines, out_extra = [], []
    for (dest, band, rate), (n, secs, amt) in sorted(lines.items()):
        amount = rnd(amt, 2, he)
        total += amount
        out_lines.append({"destination": dest, "band": band, "rate": fmt(rate, 4), "calls": n,
                          "minutes": fmt(rnd(F(secs, 60), 2), 2), "amount": fmt(amount, 2)})
    for (code, rate), (n, secs, amt) in sorted(extra.items()):
        amount = rnd(amt, 2, he)
        total += amount
        out_extra.append({"code": code, "rate": fmt(rate, 4), "calls": n, "minutes": fmt(rnd(F(secs, 60), 2), 2),
                          "amount": fmt(amount, 2)})
    if exact:
        total = rnd(grand, 2)
    return {"period_id": d["meta"]["period_id"], "customer_id": d["customer"]["customer_id"],
            "invoice_currency": d["customer"]["invoice_currency"].strip().upper(), "calls": out_calls,
            "lines": out_lines, "surcharges": out_extra, "total": fmt(total, 2)}


def cases(result, call_ids):
    """Test-case values: the selected calls, every invoice line, every surcharge line and the total."""
    calls = {c["call_id"]: c for c in result["calls"]}
    out = {}
    for cid in call_ids:
        c = calls.get(cid)
        out[f"C:{cid}"] = ((c["prefix"] or "", str(c["billed_seconds"]), c["charge"], c["surcharge"]) if c
                           else ("", "0", "0.0000", "0.0000"))
    for ln in result["lines"]:
        out[f"L:{ln['destination']}|{ln['band']}|{ln['rate']}"] = (str(ln["calls"]), ln["minutes"], ln["amount"])
    for s in result["surcharges"]:
        out[f"S:{s['code']}|{s['rate']}"] = (str(s["calls"]), s["minutes"], s["amount"])
    out["T"] = (result["total"],)
    return out


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(result, fh, indent=1)
