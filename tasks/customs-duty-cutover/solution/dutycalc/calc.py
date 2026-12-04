"""Kestrel Home Goods' replacement duty calculator (policy CTP-2026).

Documents (CTP-2026 2.1):
- HTS 2026 Revision 12 extract (reference/hts_extract.csv): column 1 General rates; a USMCA claim (SPI S) takes the
  Special rate, Free.
- Chapter 99 as printed in Revision 12, modified by the USTR notices:
  - USTR-2026-0019: List 4A (9903.88.15) is 25% for goods entered on or after 2026-08-17, except goods exported
    before 2026-08-17 and entered before 2026-09-14 (still 7.5%);
  - USTR-2026-0027: exclusions 9903.88.67 and 9903.88.69 extended through 2027-05-31; its section 3, as amended on
    2026-09-08, keeps 9903.88.68 through 2026-09-15.
  Derivative 232 headings are charged on the reported metal content value. Chapter 99 duties apply whatever the SPI.
- CBP FY2026 fees: MPF 0.3464%, minimum $33.58 and maximum $651.50 per entry, lines claiming USMCA exempt; HMF 0.125%
  on vessel entries (modes 10 and 11).
- CBP certified rates (reference/certified_rates.csv), units per US dollar, for the date of exportation; when none
  was certified that day, the last earlier certified rate.

DutyCalc 5 behaviour kept (CTP-2026 2.2), established against the deployed engine rather than its out-of-date guide:
- only the first three Chapter 99 headings listed on a line are read;
- only the whole-number part of a quantity is read;
- values and metal content values are converted to whole dollars; every amount is rounded half up;
- each line's MPF is rounded on its own and the entry's MPF is their sum; when that sum is under the minimum or over
  the maximum, the entry pays the limit, spread over its liable lines in proportion to value, the last liable line
  taking what is left;
- HMF is computed line by line and the entry's HMF is the sum.
"""
import csv
import os
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, getcontext

getcontext().prec = 50
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "reference")
CENT, DOLLAR = Decimal("0.01"), Decimal("1")

KEEP_CH99 = 3
STATISTICAL = {"9903.01.13", "9903.01.14", "9903.01.15", "9903.01.16", "9903.01.17"}
CHINA_301 = {"9903.88.01": "25", "9903.88.02": "25", "9903.88.03": "25", "9903.88.15": "LIST4A"}
STEEL_ALU = {"9903.80.01": ("0.25", "entered"), "9903.81.91": ("0.25", "content"),
             "9903.85.01": ("0.10", "entered"), "9903.85.08": ("0.10", "content")}
# exclusion heading -> last date of entry it covers
EXCLUSION_LAST_DAY = {"9903.88.67": date(2027, 5, 31), "9903.88.69": date(2027, 5, 31),
                      "9903.88.68": date(2026, 9, 15)}
LIST4A_INCREASE_DAY = date(2026, 8, 17)
IN_TRANSIT_ENTRY_DEADLINE = date(2026, 9, 14)

MPF_PCT, MPF_MIN, MPF_MAX = Decimal("0.3464"), Decimal("33.58"), Decimal("651.50")
HMF_PCT = Decimal("0.125")
SEA = ("10", "11")
LINE_ORDER = ("DUTY", "S301", "S232", "MPF", "HMF")


def half_up(x, step=CENT):
    return x.quantize(step, rounding=ROUND_HALF_UP)


def rows_of(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def general_rate(text):
    """Return (ad valorem fraction, dollars per unit) for an HTS column 1 General rate."""
    text = text.replace(" ", "")
    if text.lower() == "free":
        return Decimal(0), Decimal(0)
    pct, per_unit = Decimal(0), Decimal(0)
    for piece in text.split("+"):
        if piece.endswith("%"):
            pct = Decimal(piece[:-1]) / 100
        else:                                   # 5¢/kg, 10¢/doz., 0.4¢each
            cents = piece.split("¢")[0]
            per_unit = Decimal(cents) / 100
    return pct, per_unit


class Reference:
    def __init__(self):
        self.tariff = {r["hts_number"]: general_rate(r["general"]) for r in rows_of(os.path.join(REF, "hts_extract.csv"))}
        self.rates = {}
        for r in rows_of(os.path.join(REF, "certified_rates.csv")):
            day = date.fromisoformat(r.pop("date"))
            for cur, val in r.items():
                if val:
                    self.rates[(cur, day)] = Decimal(val)

    def usd(self, amount, currency, exported):
        if currency in ("", "USD"):
            return half_up(amount, DOLLAR)
        day = exported
        for _ in range(15):                     # weekends and holidays: last earlier certified rate
            if (currency, day) in self.rates:
                return half_up(amount / self.rates[(currency, day)], DOLLAR)
            day -= timedelta(days=1)
        raise ValueError(f"no certified {currency} rate near {exported}")


def whole_units(quantity):
    number = ""
    for ch in quantity.strip():
        if ch.isdigit() or ch == ".":
            number += ch
        else:
            break
    return Decimal(number.split(".")[0] or "0")


def section_301_rate(heading, exported, entered):
    rate = CHINA_301[heading]
    if rate != "LIST4A":
        return Decimal(rate) / 100
    if entered < LIST4A_INCREASE_DAY:
        return Decimal("0.075")
    if exported < LIST4A_INCREASE_DAY and entered < IN_TRANSIT_ENTRY_DEADLINE:
        return Decimal("0.075")
    return Decimal("0.25")


def run(batch_dir):
    ref = Reference()
    entries = rows_of(os.path.join(batch_dir, "entries.csv"))
    lines = {}
    for ln in rows_of(os.path.join(batch_dir, "lines.csv")):
        lines.setdefault(ln["entry_no"], []).append(ln)
    result = []
    for entry in entries:
        eno = entry["entry_no"]
        exported = date.fromisoformat(entry["export_date"])
        entered = date.fromisoformat(entry["entry_date"])
        by_sea = entry["mode_of_transport"] in SEA
        computed = []
        for ln in sorted(lines.get(eno, []), key=lambda x: int(x["line_no"])):
            cur = ln["currency"].upper()
            value = ref.usd(Decimal(ln["invoice_value"]), cur, exported)
            usmca = ln["spi"].upper() == "S"
            amounts = {}
            if not usmca:
                pct, per_unit = ref.tariff[ln["hts_number"]]
                amounts["DUTY"] = half_up(value * pct + per_unit * whole_units(ln["quantity"]))
            read = [h.strip() for h in ln["ch99_numbers"].split(";") if h.strip()][:KEEP_CH99]
            excluded = any(h in EXCLUSION_LAST_DAY and entered <= EXCLUSION_LAST_DAY[h] for h in read)
            for h in read:
                if h in CHINA_301 and "S301" not in amounts and not excluded:
                    amounts["S301"] = half_up(value * section_301_rate(h, exported, entered))
                if h in STEEL_ALU and "S232" not in amounts:
                    rate, base = STEEL_ALU[h]
                    dutiable = value
                    if base == "content" and ln["metal_content_value"]:
                        dutiable = ref.usd(Decimal(ln["metal_content_value"]), cur, exported)
                    amounts["S232"] = half_up(dutiable * Decimal(rate))
            computed.append({"line": ln["line_no"], "value": value, "mpf_liable": not usmca, "amounts": amounts,
                             "MPF": half_up(value * MPF_PCT / 100) if not usmca else Decimal(0),
                             "HMF": half_up(value * HMF_PCT / 100) if by_sea else Decimal(0)})
        liable = [c for c in computed if c["mpf_liable"]]
        entry_mpf = sum((c["MPF"] for c in liable), Decimal(0))
        if liable and not MPF_MIN <= entry_mpf <= MPF_MAX:
            entry_mpf = MPF_MIN if entry_mpf < MPF_MIN else MPF_MAX
            base = sum(c["value"] for c in liable)
            spread = Decimal(0)
            for c in liable[:-1]:
                c["MPF"] = half_up(entry_mpf * c["value"] / base)
                spread += c["MPF"]
            liable[-1]["MPF"] = entry_mpf - spread
        entry_hmf = sum((c["HMF"] for c in computed), Decimal(0))
        for c in computed:
            c["amounts"]["MPF"], c["amounts"]["HMF"] = c["MPF"], c["HMF"]
            for code in LINE_ORDER:
                amount = c["amounts"].get(code, Decimal(0))
                if amount > 0:
                    result.append((eno, c["line"], code, f"{amount:.2f}"))
        for code, amount in (("MPF", entry_mpf), ("HMF", entry_hmf)):
            if amount > 0:
                result.append((eno, "", code, f"{amount:.2f}"))
    return result


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["entry_no", "line_no", "code", "amount"])
        out.writerows(rows)
