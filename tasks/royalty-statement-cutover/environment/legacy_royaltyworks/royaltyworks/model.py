"""Reference model for royalty-statement-cutover: HLM-ROY-2026 documents + RoyaltyWorks 3 behaviour.

compute(d, flags) returns the statements of one period: {"period_id", "statements": [...]}, amounts as "0.00".
- no flags                -> the correct replacement (must equal solution/royalties);
- LEGACY flags            -> RoyaltyWorks 3 as deployed (profile HARROW-2026); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date RoyaltyWorks guide or a
                             natural reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction). The documents' tables are read from reference.json next to this file.
"""
import csv
import json
import math
import os
from collections import defaultdict
from datetime import date
from fractions import Fraction as F

LEGACY = {  # RoyaltyWorks 3's HARROW-2026 profile was last updated in 2025
    "P1_2025_notice": "the 2025 Mechanical Rate Notice for every sale (the 2026 notice applies to sales from "
                      "2026-01-01)",
    "P2_pre_a3_sync": "sync royalty 50% for every licence (Amendment 3: 60% for licences dated from 2026-03-01)",
    "P3_a1_print": "print royalty 12.5% of Amendment 1 section 2 (Amendment 2 replaced it: 15% for receipts from "
                   "2025-07-01)",
}
GUIDE = {  # what the RoyaltyWorks 3 guide says the system does (it doesn't)
    "S1_all_writers_paid": "every writer row of a split sheet is paid (system: only the first four writer rows)",
    "S3_statement_rounding": "royalties accumulated unrounded and rounded at statement level (system: each writer's "
                             "royalty on each line rounded half up to the cent)",
    "S4_scaled_shares": "a split sheet that does not total 100% is scaled to 100% (system: the difference goes to "
                        "the first writer row)",
    "S5_exact_shares": "shares read exactly as written (system: a percentage to two decimals, truncated)",
}
OTHER = {  # natural readings that differ from the documents or the deployed system
    "S2_date_order": "royalties applied to advances in date order across the period (system: income-file order, "
                     "line by line)",
    "S2_pro_rata": "recoupment at statement level, the paid part spread pro rata over the lines",
    "S3_half_even": "royalties rounded half to even",
    "S4_remainder_unpaid": "a split sheet that does not total 100% pays the shares as read; nobody gets the "
                           "difference",
    "D1_latest_notice": "2026 Mechanical Rate Notice for every sale, whatever the date of sale",
    "D2_no_cc_cap": "controlled rate with no album cap",
    "D3_a2_replaces_all": "Amendment 2 read as replacing all of Amendment 1, so the album cap reverts to the 2019 "
                          "form's 12 (Amendment 1 section 3 is still in force: 10)",
    "D4_treaty_without_certificate": "treaty rate by residence even when no certificate is on file",
    "D5_fx_received_month": "FX at the month-end rate of the month the payment was received",
    "D6_pooled_advances": "every advance of a writer recouped from all of the writer's royalties",
    "D7_a3_every_licence": "Amendment 3's 60% applied to every sync licence in a statement period that ends after "
                           "2026-03-01",
    "D8_exact_minutes": "per-minute rate on the exact playing time (not per minute or fraction thereof)",
    "D9_withhold_foreign_source": "sub-publisher (foreign-source) royalties withheld like US-source music",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
STATEMENT_FIELDS = ["earnings", "recoupment", "withholding", "payable", "carried_forward"]

# ---- Standard Songwriter Agreement (2019 form); A1; A2 (replaces only A1 s.2); A3 (sync) ------------------
CONTROLLED_SHARE = F(3, 4)              # clause 7.2: 75% of the minimum statutory (per-track) rate
CAP_2019, CAP_A1, A1_FROM = 12, 10, date(2025, 1, 1)   # clause 7.3; Amendment 1 s.3 (sales from 2025-01-01)
SYNC_2019, SYNC_A3, A3_FROM = F(1, 2), F(3, 5), date(2026, 3, 1)  # clause 5.4; Amendment 3 (licence date)
PRINT_2019, PRINT_A1, PRINT_A2 = F(1, 10), F(1, 8), F(3, 20)      # clause 5.5; A1 s.2; A2 (replaces A1 s.2)
A2_FROM = date(2025, 7, 1)              # Amendment 2: receipts from 2025-07-01
MINIMUM = F(50)                         # clause 6.2: balances under $50.00 are carried forward
WRITER_ROLES = {"CA", "C", "A"}
# ---- RoyaltyWorks 3 ----------------------------------------------------------------------------------------
WRITER_SLOTS = 4                        # only the first four writer rows of a split sheet are read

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
    return date.fromisoformat(s)


def line_date(src, r):
    if src == "DSP":
        y, m = r["sale_month"].split("-")
        return date(int(y), int(m), 1)
    if src == "PRO":
        y, q = r["performance_period"].split("Q")
        return date(int(y), 3 * int(q), 1)
    if src == "SYNC":
        return iso(r["licence_date"])
    return iso(r["statement_period_end"])


def load(pdir):
    with open(os.path.join(pdir, "period.json")) as f:
        meta = json.load(f)
    splits = defaultdict(list)
    for r in read_csv(os.path.join(pdir, "splits.csv")):
        splits[r["work_id"]].append(r)
    lines = []
    for spec in meta["income_files"]:
        src = spec["source"].upper()
        for r in read_csv(os.path.join(pdir, spec["path"])):
            kind = {"DSP": "MECH", "PRO": "PERF", "SYNC": "SYNC"}.get(src) or r["income_type"].upper()
            lines.append({"src": src, "kind": kind, "id": r["line_id"], "work": r["work_id"], "row": r,
                          "date": line_date(src, r)})
    return {"meta": meta, "writers": read_csv(os.path.join(pdir, "writers.csv")),
            "agreements": {r["agreement_id"]: r for r in read_csv(os.path.join(pdir, "agreements.csv"))},
            "splits": splits, "lines": lines,
            "releases": {r["release_id"]: r for r in read_csv(os.path.join(pdir, "releases.csv"))}}


def money(x, half_even=False):
    """Round a Fraction of dollars to cents (half up, or half to even), symmetric for negatives."""
    if x < 0:
        return -money(-x, half_even)
    cents = x * 100
    whole, rem = divmod(cents.numerator, cents.denominator)
    twice = 2 * rem
    if twice > cents.denominator or (twice == cents.denominator and (not half_even or whole % 2 == 1)):
        whole += 1
    return F(whole, 100)


def fmt(x):
    cents = x * 100
    assert cents.denominator == 1, x
    c = int(cents)
    return f"{'-' if c < 0 else ''}{abs(c) // 100}.{abs(c) % 100:02d}"


def parse_share(text):
    t = text.strip().rstrip("%").strip()
    if "/" in t:
        a, b = t.split("/")
        return F(int(a), int(b)) * 100
    return F(t)


def read_sheet(rows, f):
    """[(ipi, agreement_id, percent)] of the writer rows that are paid."""
    writers = [r for r in rows if r["role"].upper() in WRITER_ROLES]
    pct = [parse_share(r["share"]) for r in writers]
    if "S5_exact_shares" not in f:
        pct = [F(math.floor(p * 100), 100) for p in pct]
    total = sum(pct, F(0))
    if pct and total != 100:
        if "S4_scaled_shares" in f:
            pct = [p * 100 / total for p in pct]
        elif "S4_remainder_unpaid" not in f:
            pct[0] += 100 - total
    paid = list(zip(writers, pct))
    if "S1_all_writers_paid" not in f:
        paid = paid[:WRITER_SLOTS]
    return [(w["ipi"], w["agreement_id"], p) for w, p in paid]


def notice_for(sale, f):
    notices = sorted(ref()["notices"], key=lambda n: n["effective"])
    if "P1_2025_notice" in f:
        n = next(x for x in notices if x["effective"].startswith("2025"))
    elif "D1_latest_notice" in f:
        n = notices[-1]
    else:
        n = [x for x in notices if iso(x["effective"]) <= sale][-1]
    return F(n["per_track_cents"]) / 100, F(n["per_minute_cents"]) / 100


def unit_rate(d, r, f):
    y, m = r["sale_month"].split("-")
    sale = date(int(y), int(m), 1)
    track, minute = notice_for(sale, f)
    rel = d["releases"].get(r["release_id"])
    if rel and rel["controlled"].upper() == "Y":
        rate = CONTROLLED_SHARE * track
        n = int(rel["controlled_compositions"])
        if "D2_no_cc_cap" not in f:
            cap = CAP_2019 if ("D3_a2_replaces_all" in f or sale < A1_FROM) else CAP_A1
            if n > cap:
                rate = rate * cap / n
        return rate
    mm, ss = r["playing_time"].split(":")
    seconds = 60 * int(mm) + int(ss)
    minutes = F(seconds, 60) if "D8_exact_minutes" in f else math.ceil(F(seconds, 60))
    return max(track, minute * minutes)


def fx(d, r, f):
    day = iso(r["statement_period_end"])
    if "D5_fx_received_month" in f:
        day = iso(r["received_date"])
    key = f"{day.year:04d}-{day.month:02d}"
    match = [v for k, v in ref()["fx"].items() if k.startswith(key) and k.endswith("|" + r["currency"].upper())]
    assert len(match) == 1, (key, r["currency"])
    return F(match[0])


def gross(d, line, f):
    r = line["row"]
    if line["src"] == "DSP":
        if r["config"].upper() == "STREAM":
            return F(r["amount"])
        return int(r["units"]) * unit_rate(d, r, f)
    if line["src"] == "PRO":
        return F(r["amount"])
    if line["src"] == "SYNC":
        return F(r["fee"])
    return F(r["amount"]) * fx(d, r, f)


def royalty_rate(d, line, agreement, f):
    k = line["kind"]
    if k == "MECH":
        return F(agreement["mechanical_pct"]) / 100
    if k == "PERF":
        return F(agreement["performance_pct"]) / 100
    if k == "SYNC":
        if "P2_pre_a3_sync" in f:
            return SYNC_2019
        if "D7_a3_every_licence" in f:
            return SYNC_A3 if iso(d["meta"]["period_end"]) >= A3_FROM else SYNC_2019
        return SYNC_A3 if iso(line["row"]["licence_date"]) >= A3_FROM else SYNC_2019
    received = iso(line["row"]["received_date"])
    if received < A1_FROM:
        return PRINT_2019
    if received < A2_FROM or "P3_a1_print" in f:
        return PRINT_A1
    return PRINT_A2


def withholding_rate(writer, line, f):
    res = writer["residence"].upper()
    if res == "US" or (line["src"] == "SUBPUB" and "D9_withhold_foreign_source" not in f):
        return F(0)
    treaty = ref()["treaty"].get(res)
    if treaty and (writer["treaty_certificate"].upper() == "Y" or "D4_treaty_without_certificate" in f):
        return F(treaty["audiovisual" if line["kind"] == "SYNC" else "music"]) / 100
    return F(ref()["default_rate"]) / 100


def pools(d, f):
    """agreement_id -> pool key (cross-collateralised agreements share one pool)."""
    parent = {a: a for a in d["agreements"]}

    def find(a):
        while parent[a] != a:
            a = parent[a]
        return a
    for a, r in d["agreements"].items():
        other = r["cross_collateralised_with"]
        if other and other in parent:
            parent[find(a)] = find(other)
    if "D6_pooled_advances" in f:
        return {a: r["writer_ipi"] for a, r in d["agreements"].items()}
    return {a: find(a) for a in d["agreements"]}


def compute(d, flags=(), trace=None):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    exact = "S3_statement_rounding" in f
    he = "S3_half_even" in f
    writers = {w["ipi"]: w for w in d["writers"]}
    pool_of = pools(d, f)
    balance = defaultdict(F)
    for a, r in d["agreements"].items():
        balance[pool_of[a]] += F(r["unrecouped_balance"] or 0)
    start = dict(balance)
    order = list(d["lines"])
    if "S2_date_order" in f:
        order.sort(key=lambda ln: ln["date"])
    sheets = {}
    entries = []                                      # (ipi, line, royalty, withholding rate, pool)
    for line in order:
        if line["work"] not in sheets:
            sheets[line["work"]] = read_sheet(d["splits"].get(line["work"], []), f)
        g = gross(d, line, f)
        for ipi, agr, pct in sheets[line["work"]]:
            a = d["agreements"][agr]
            x = g * pct / 100 * royalty_rate(d, line, a, f)
            entries.append((ipi, line, x if exact else money(x, he), withholding_rate(writers[ipi], line, f),
                            pool_of[agr]))
    paid = []                                         # (entry, recouped, paid part)
    if "S2_pro_rata" in f:
        tot = defaultdict(F)
        for e in entries:
            tot[e[4]] += e[2]
        part = {p: (min(balance[p], t) / t if t else F(0)) for p, t in tot.items()}
        for e in entries:
            rec = e[2] * part[e[4]]
            paid.append((e, rec, e[2] - rec))
        for p, t in tot.items():
            balance[p] -= min(balance[p], t)
    else:
        for e in entries:
            rec = min(balance[e[4]], e[2])
            balance[e[4]] -= rec
            paid.append((e, rec, e[2] - rec))
    per = defaultdict(lambda: {"e": F(0), "r": F(0), "w": F(0), "lines": []})
    for (ipi, line, x, rate, _), rec, part in paid:
        s = per[ipi]
        s["e"] += x
        s["r"] += rec
        s["w"] += part * rate
        s["lines"].append({"line_id": line["id"], "work_id": line["work"], "royalty": fmt(money(x, he))})
    out = []
    for w in d["writers"]:
        s = per[w["ipi"]]
        e, r = (money(s["e"]), money(s["r"])) if exact else (s["e"], s["r"])
        wh = money(s["w"], he)
        total = F(w["carried_forward"] or 0) + e - r - wh
        pay, cf = (total, F(0)) if total >= MINIMUM else (F(0), total)
        out.append({"writer_ipi": w["ipi"], "earnings": fmt(e), "recoupment": fmt(r), "withholding": fmt(wh),
                    "payable": fmt(pay), "carried_forward": fmt(cf), "lines": s["lines"]})
    if trace is not None:
        earned = defaultdict(F)
        for e in entries:
            earned[e[4]] += e[2]
        trace["pools"] = {p: (start.get(p, F(0)), earned.get(p, F(0))) for p in set(start) | set(earned)}
        trace["max_writers"] = max((len([r for r in rows if r["role"].upper() in WRITER_ROLES])
                                    for rows in d["splits"].values()), default=0)
    return {"period_id": d["meta"]["period_id"], "statements": out}


def cases(result, share_keys):
    """Test-case values: statements by writer, plus the selected share lines (a missing line is 0.00)."""
    out, lines = {}, {}
    for s in result["statements"]:
        out[f"W:{s['writer_ipi']}"] = tuple(s[k] for k in STATEMENT_FIELDS)
        for ln in s["lines"]:
            lines[(s["writer_ipi"], ln["line_id"])] = ln["royalty"]
    for ipi, line_id in share_keys:
        out[f"L:{ipi}:{line_id}"] = (lines.get((ipi, line_id), "0.00"),)
    return out


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(result, fh, indent=1)
