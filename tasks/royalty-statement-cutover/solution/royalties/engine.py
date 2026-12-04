"""Harrow Lane's replacement royalty engine: HLM-ROY-2026 (Standard Songwriter Agreement 2019 form with Amendments
1-3, the writers' schedules, the Mechanical Rate Notices, the Withholding Schedule 2026 and the FX Policy), with
RoyaltyWorks 3's behaviour wherever those documents leave a detail open (HLM-ROY-2026 1.2).

RoyaltyWorks 3 behaviour kept (established against the deployed system, not its out-of-date guide):
- a share is read as a percentage to two decimals, truncated ("1/3" and "33.3333" are both 33.33%);
- when a split sheet's writer shares do not total 100%, the first writer row takes the difference;
- only the first four writer rows of a split sheet are paid;
- each writer's royalty on each income line is rounded half up to the cent;
- royalties are applied to advances line by line, in the order of the income files in period.json and of the rows
  in each file; withholding is computed once per statement on the paid parts and rounded half up.
"""
import csv
import json
import os
from collections import defaultdict
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal as D, getcontext

getcontext().prec = 80
HERE = os.path.dirname(os.path.abspath(__file__))
CENT, ZERO, HUNDRED = D("0.01"), D("0.00"), D(100)

# Mechanical Rate Notices: (in force from date of sale, dollars per track, dollars per minute or fraction thereof)
NOTICES = [(date(2026, 1, 1), D("0.1315"), D("0.0253")), (date(2025, 1, 1), D("0.1290"), D("0.0248"))]
CONTROLLED_RATE = D("0.75")                                   # form clause 7.2
ALBUM_CAPS = [(date(2025, 1, 1), 10), (date(1900, 1, 1), 12)]  # Amendment 1 s.3; form clause 7.3
SYNC_RATES = [(date(2026, 3, 1), D("0.60")), (date(1900, 1, 1), D("0.50"))]   # Amendment 3 by licence date; 5.4
# print: Amendment 2 (receipts from 2025-07-01); Amendment 1 s.2; form clause 5.5
PRINT_RATES = [(date(2025, 7, 1), D("0.15")), (date(2025, 1, 1), D("0.125")), (date(1900, 1, 1), D("0.10"))]
PAYMENT_MINIMUM = D("50.00")                                   # form clause 6.2
DEFAULT_WITHHOLDING = D("0.30")
TREATY = {  # Withholding Schedule 2026: residence -> (music royalties, audiovisual royalties)
    "AU": ("0.05", "0.05"), "CA": ("0.00", "0.10"), "DE": ("0.00", "0.00"), "ES": ("0.05", "0.08"),
    "FR": ("0.00", "0.00"), "GB": ("0.00", "0.00"), "IE": ("0.00", "0.00"), "JM": ("0.10", "0.10"),
    "JP": ("0.00", "0.00"), "KR": ("0.10", "0.15"), "MX": ("0.10", "0.10"), "NL": ("0.00", "0.00"),
    "NZ": ("0.05", "0.05"), "SE": ("0.00", "0.00"), "ZA": ("0.00", "0.00"),
}
WRITER_ROLES = ("CA", "C", "A")
READ_SLOTS = 4


def table(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def in_force(schedule, day):
    return next(value for start, value in schedule if day >= start)


def fx_table():
    rates = {}
    for row in table(os.path.join(HERE, "fx_month_end_rates.csv")):
        rates[(row["month_end"][:7], row["currency"].upper())] = D(row["usd_per_unit"])
    return rates


def percent(text):
    """A split-sheet share as RoyaltyWorks 3 reads it: percent, two decimals, truncated."""
    t = text.strip().replace("%", "").strip()
    if "/" in t:
        num, den = t.split("/")
        value = D(num.strip()) * HUNDRED / D(den.strip())
    else:
        value = D(t)
    return value.quantize(CENT, rounding=ROUND_DOWN)


class Period:
    def __init__(self, root):
        with open(os.path.join(root, "period.json")) as f:
            meta = json.load(f)
        self.period_id = meta["period_id"]
        self.writers = table(os.path.join(root, "writers.csv"))
        self.agreements = {a["agreement_id"]: a for a in table(os.path.join(root, "agreements.csv"))}
        self.releases = {r["release_id"]: r for r in table(os.path.join(root, "releases.csv"))}
        self.sheets = defaultdict(list)
        for row in table(os.path.join(root, "splits.csv")):
            self.sheets[row["work_id"]].append(row)
        self.files = [(spec["source"].strip().upper(), table(os.path.join(root, spec["path"])))
                      for spec in meta["income_files"]]
        self.fx = fx_table()
        self._paid = {}

    def paid_writers(self, work_id):
        if work_id not in self._paid:
            rows = [r for r in self.sheets.get(work_id, []) if r["role"].strip().upper() in WRITER_ROLES]
            shares = [percent(r["share"]) for r in rows]
            if shares:
                shares[0] += HUNDRED - sum(shares)
            self._paid[work_id] = list(zip(rows, shares))[:READ_SLOTS]
        return self._paid[work_id]


def recoupment_groups(agreements):
    """Agreements joined by cross-collateralisation share one unrecouped balance."""
    links = defaultdict(set)
    for aid, row in agreements.items():
        other = row["cross_collateralised_with"]
        if other in agreements:
            links[aid].add(other)
            links[other].add(aid)
    group = {}
    for aid in agreements:
        if aid in group:
            continue
        seen, todo = {aid}, [aid]
        while todo:
            for nxt in links[todo.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    todo.append(nxt)
        for member in seen:
            group[member] = min(seen)
    return group


def receipts(period, source, row):
    """Receipts of one income line as (numerator, divisor), so that exact ties survive the album-cap division."""
    if source == "DSP":
        if row["config"].strip().upper() == "STREAM":
            return D(row["amount"]), 1
        year, month = row["sale_month"].split("-")
        sold = date(int(year), int(month), 1)
        per_track, per_minute = next((t, m) for start, t, m in NOTICES if sold >= start)
        units = D(row["units"])
        release = period.releases.get(row["release_id"])
        if release and release["controlled"].strip().upper() == "Y":
            n, cap = int(release["controlled_compositions"]), in_force(ALBUM_CAPS, sold)
            if n > cap:
                return units * CONTROLLED_RATE * per_track * cap, n
            return units * CONTROLLED_RATE * per_track, 1
        mm, ss = row["playing_time"].split(":")
        minutes = -(-(int(mm) * 60 + int(ss)) // 60)
        return units * max(per_track, per_minute * minutes), 1
    if source == "PRO":
        return D(row["amount"]), 1
    if source == "SYNC":
        return D(row["fee"]), 1
    month_end = row["statement_period_end"][:7]
    return D(row["amount"]) * period.fx[(month_end, row["currency"].strip().upper())], 1


def royalty_share(agreement, kind, row):
    if kind == "MECH":
        return D(agreement["mechanical_pct"]) / HUNDRED
    if kind == "PERF":
        return D(agreement["performance_pct"]) / HUNDRED
    if kind == "SYNC":
        return in_force(SYNC_RATES, date.fromisoformat(row["licence_date"]))
    return in_force(PRINT_RATES, date.fromisoformat(row["received_date"]))


def withholding_rate(writer, source, kind):
    residence = writer["residence"].strip().upper()
    if residence == "US" or source == "SUBPUB":      # US persons; foreign-source royalties
        return ZERO
    if writer["treaty_certificate"].strip().upper() == "Y" and residence in TREATY:
        return D(TREATY[residence][1 if kind == "SYNC" else 0])
    return DEFAULT_WITHHOLDING


class Account:
    def __init__(self):
        self.earnings = self.recouped = self.taxable = ZERO
        self.lines = []


def run(root):
    period = Period(root)
    group = recoupment_groups(period.agreements)
    unrecouped = defaultdict(lambda: ZERO)
    for aid, row in period.agreements.items():
        unrecouped[group[aid]] += D(row["unrecouped_balance"] or "0")
    writers = {w["ipi"]: w for w in period.writers}
    accounts = defaultdict(Account)
    for source, rows in period.files:                                  # income-file order, line by line
        for row in rows:
            kind = {"DSP": "MECH", "PRO": "PERF", "SYNC": "SYNC"}.get(source) or row["income_type"].strip().upper()
            num, div = receipts(period, source, row)
            for writer_row, share in period.paid_writers(row["work_id"]):
                agreement = period.agreements[writer_row["agreement_id"]]
                exact = num * share * royalty_share(agreement, kind, row) / (HUNDRED * div)
                royalty = exact.quantize(CENT, rounding=ROUND_HALF_UP)
                pool = group[agreement["agreement_id"]]
                applied = min(unrecouped[pool], royalty)
                unrecouped[pool] -= applied
                acct = accounts[writer_row["ipi"]]
                acct.earnings += royalty
                acct.recouped += applied
                acct.taxable += (royalty - applied) * withholding_rate(writers[writer_row["ipi"]], source, kind)
                acct.lines.append({"line_id": row["line_id"], "work_id": row["work_id"], "royalty": f"{royalty:.2f}"})
    statements = []
    for w in period.writers:
        acct = accounts[w["ipi"]]
        withheld = acct.taxable.quantize(CENT, rounding=ROUND_HALF_UP)
        balance = D(w["carried_forward"] or "0") + acct.earnings - acct.recouped - withheld
        paid = balance if balance >= PAYMENT_MINIMUM else ZERO
        statements.append({"writer_ipi": w["ipi"], "earnings": f"{acct.earnings:.2f}",
                           "recoupment": f"{acct.recouped:.2f}", "withholding": f"{withheld:.2f}",
                           "payable": f"{paid:.2f}", "carried_forward": f"{balance - paid:.2f}",
                           "lines": acct.lines})
    return {"period_id": period.period_id, "statements": statements}


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
