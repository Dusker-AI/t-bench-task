"""Reference model for customs-duty-cutover: HTS extract + Chapter 99 + USTR notices + FY2026 user fees + CBP's
currency conversion rule, with DutyCalc 5's behaviour wherever those documents leave a detail open (CTP-2026 2.2).

compute(d, flags) returns sorted rows (entry_no, line_no, code, amount) as strings; line_no is "" for an entry's fees.
- no flags                -> the correct replacement calculator (must equal solution/dutycalc);
- LEGACY flags            -> DutyCalc 5 as deployed (HTS Rev. 12 Chapter 99 data, FY2025 fee table, FX at the entry
                             date); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date DutyCalc 5 guide or a
                             natural reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction). Each amount is rounded once, to the cent; converted values to the whole dollar.
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date
from fractions import Fraction as F

LEGACY = {  # what DutyCalc 5 still runs (CTP-2026 2.3); the documents govern these
    "L1_fy2025_fees": "MPF minimum $32.71 and maximum $634.62 from the FY2025 fee table (FY2026: $33.58 / $651.50)",
    "L2_rev12_301": "Section 301 data as of HTS Rev. 12: List 4A at 7.5% whatever the date, and every product "
                    "exclusion ending after 2026-08-31 (the July-September 2026 USTR notices are not loaded)",
    "L3_fx_entry_date": "foreign currency converted at the rate for the date of entry (rule: date of exportation)",
}
GUIDE = {  # what the DutyCalc 5 guide says the engine does (it doesn't)
    "S1_every_ch99": "every Chapter 99 heading on a line is read (engine: only the first three)",
    "S2_half_even": "amounts rounded half to even (engine: half up)",
    "S3_mpf_on_total": "MPF computed on the entry's total value and rounded once, then spread over the lines "
                       "(engine: each line's MPF rounded, summed, and spread only when the minimum or maximum applies)",
    "S4_alloc_largest": "rounding difference of a spread MPF put on the largest line (engine: the last line)",
    "S5_qty_decimal": "quantity read with its decimals (engine: whole-number part only)",
}
OTHER = {  # natural readings that differ from the documents
    "D1_no_in_transit": "List 4A at 25% for every entry from 2026-08-17 (USTR-2026-0019 sec. 3 in-transit exemption missed)",
    "D2_notice3_replaces_all": "the 2026-09-08 technical amendment read as replacing the whole 2026-08-25 notice, so "
                               "9903.88.67/.69 end after 2026-08-31 (it replaces only section 3)",
    "D2_ignore_notice3": "the 2026-09-08 technical amendment missed, so 9903.88.68 ends after 2026-08-31 (amended: "
                         "after 2026-09-15)",
    "D4_232_full_value": "Section 232 on a derivative article charged on the full entered value (note 16(m)/19(k): "
                         "metal content value)",
    "D5_spi_removes_ch99": "a USMCA claim (SPI S) also removes Chapter 99 duties (note 2: it does not)",
    "D6_fx_next_day": "no rate certified on the export date -> the next certified rate (rule: the last earlier one)",
    "D7_no_usmca_mpf_exemption": "MPF charged on lines claiming USMCA (fee notice: exempt)",
    "D8_no_hmf": "no HMF (the visible batch has no vessel entries)",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
LINE_CODES = ["DUTY", "S301", "S232", "MPF", "HMF"]
ENTRY_CODES = ["MPF", "HMF"]
CENT = F(1, 100)

# ---- HTS 2026 Revision 12 extract ----------------------------------------------------------------------------------
SPECIAL = "Free (A, AU, BH, CL, CO, D, E, IL, JO, KR, MA, OM, P, PA, PE, S, SG)"
HTS_ROWS = [  # statistical reporting number, article description, unit of quantity, general, special, column 2
    ("0409.00.0035", "Natural honey: Other: In containers holding 5 kg or less", "kg", "1.9¢/kg", SPECIAL, "6.6¢/kg"),
    ("0902.30.0010", "Black tea (fermented), in immediate packings of a content not exceeding 3 kg: In tea bags",
     "kg", "Free", "", "Free"),
    ("1509.20.2000", "Extra virgin olive oil: Weighing with the immediate container under 18 kg", "kg", "5¢/kg",
     SPECIAL, "18.7¢/kg"),
    ("1806.32.0400", "Chocolate in blocks, slabs or bars, not filled: Other", "kg", "3.4¢/kg + 2.5%", SPECIAL,
     "8.8¢/kg + 25%"),
    ("2007.99.6500", "Jams, fruit jellies, marmalades and fruit pastes: Other: Of other fruit", "kg", "4.5%",
     SPECIAL, "35%"),
    ("3406.00.0000", "Candles, tapers and the like", "kg", "Free", "", "27.5%"),
    ("3924.10.4000", "Tableware and kitchenware, of plastics: Other", "kg", "3.4%", SPECIAL, "80%"),
    ("3924.90.5650", "Other household articles and toilet articles, of plastics: Other", "kg", "3.4%", SPECIAL,
     "80%"),
    ("4414.90.0000", "Wooden frames for paintings, photographs, mirrors or similar objects: Other", "No.", "3.9%",
     SPECIAL, "33.3%"),
    ("4602.19.8000", "Basketwork and wickerwork of other vegetable materials: Other", "No.", "4.5%", SPECIAL, "45%"),
    ("5702.42.2020", "Carpets and other textile floor coverings, woven, made up, of man-made textile materials: "
                     "Other", "m²", "2.7%", SPECIAL, "40%"),
    ("5703.31.2000", "Carpets and other textile floor coverings, tufted, of nylon or other polyamides: Other", "m²",
     "6%", SPECIAL, "40%"),
    ("6301.40.0020", "Blankets and traveling rugs of synthetic fibers: Woven", "No.", "8.5%", SPECIAL, "65%"),
    ("6302.31.9020", "Other bed linen, of cotton: Other: Sheets", "No.", "6.7%", SPECIAL, "45%"),
    ("6302.60.0020", "Toilet linen and kitchen linen, of terry toweling of cotton: Towels", "doz.", "9.1%",
     SPECIAL, "40%"),
    ("6303.92.2010", "Curtains (including drapes) and interior blinds, of synthetic fibers: Other", "kg", "11.3%",
     SPECIAL, "90%"),
    ("6304.92.0000", "Other furnishing articles, not knitted or crocheted, of cotton", "kg", "6.3%", SPECIAL, "90%"),
    ("6702.90.6500", "Artificial flowers, foliage and fruit, of other materials: Other", "No.", "17%", SPECIAL,
     "71.5%"),
    ("6911.10.8010", "Tableware and kitchenware, of porcelain or china: Other: Cups and mugs", "doz.", "20.8%",
     SPECIAL, "75%"),
    ("6912.00.4810", "Ceramic tableware and kitchenware, other than of porcelain or china: Other: Mugs", "doz.",
     "9.8%", SPECIAL, "55%"),
    ("7009.92.5000", "Glass mirrors, framed: Exceeding 929 cm² in reflecting area", "No.", "6.5%", SPECIAL, "60%"),
    ("7013.37.4000", "Drinking glasses, other than of glass-ceramics: Other: Other", "doz.", "10¢/doz. + 8.6%",
     SPECIAL, "50¢/doz. + 60%"),
    ("7013.99.5000", "Glassware of a kind used for table, kitchen or indoor decoration: Other: Other", "No.", "6%",
     SPECIAL, "60%"),
    ("7217.10.9000", "Wire of iron or nonalloy steel, not plated or coated: Other", "kg", "Free", "", "25%"),
    ("7318.15.2095", "Threaded screws and bolts, of iron or steel: Other", "kg", "8.5%", SPECIAL, "45%"),
    ("7323.93.0080", "Table, kitchen or other household articles, of stainless steel: Other", "No.", "2%", SPECIAL,
     "40%"),
    ("7323.99.9080", "Table, kitchen or other household articles, of iron or steel, other: Other", "No.", "3.4%",
     SPECIAL, "40%"),
    ("7326.20.0071", "Articles of iron or steel wire: Other", "kg", "3.9%", SPECIAL, "45%"),
    ("7607.11.9090", "Aluminum foil, not backed, rolled, of a thickness not exceeding 0.2 mm: Other", "kg", "5.3%",
     SPECIAL, "35%"),
    ("7615.10.7130", "Table, kitchen or other household articles of aluminum: Cooking and kitchen ware: Cast: Other",
     "No.", "3.1%", SPECIAL, "40%"),
    ("7616.99.5190", "Other articles of aluminum: Other", "No.", "2.5%", SPECIAL, "45%"),
    ("8211.91.5070", "Table knives having fixed blades, with stainless steel handles: Other", "No.",
     "0.4¢ each + 4.9%", SPECIAL, "2¢ each + 45%"),
    ("8215.99.5000", "Spoons, forks, ladles and similar kitchen or tableware, of stainless steel: Other", "No.",
     "1¢ each + 4%", SPECIAL, "5¢ each + 40%"),
    ("8509.40.0025", "Food grinders and processors; fruit or vegetable juice extractors: Food processors and "
                     "blenders", "No.", "4.2%", SPECIAL, "35%"),
    ("8516.71.0020", "Coffee or tea makers: Drip-type coffee makers", "No.", "2.7%", SPECIAL, "35%"),
    ("9401.61.6011", "Seats with wooden frames, upholstered: Other: Chairs: Household", "No.", "Free", "", "40%"),
    ("9403.20.0090", "Other metal furniture: Other", "No.", "Free", "", "45%"),
    ("9403.60.8081", "Other wooden furniture: Other", "No.", "Free", "", "40%"),
    ("9404.90.1000", "Pillows, cushions and similar furnishings: Of cotton", "No.", "5.3%", SPECIAL, "45%"),
    ("9405.21.8010", "Electric table, desk, bedside or floor-standing luminaires, LED: Other", "No.", "3.9%",
     SPECIAL, "35%"),
]
HTS = {r[0]: r for r in HTS_ROWS}
UNIT_CODE = {"No.": "NO", "doz.": "DOZ", "kg": "KG", "m²": "M2"}

# ---- Chapter 99, subchapter III, as of HTS 2026 Revision 12 ---------------------------------------------------------
CH99_ROWS = [  # heading, kind, article description, rate of duty as printed in Rev. 12
    ("9903.01.13", "report", "Statistical reporting: goods imported from Canada or Mexico by truck or rail", "No change"),
    ("9903.01.14", "report", "Statistical reporting: consumer household goods covered by the household goods "
                             "monitoring program", "No change"),
    ("9903.01.15", "report", "Statistical reporting: articles of iron or steel for which the country of melt and "
                             "pour is declared", "No change"),
    ("9903.01.16", "report", "Statistical reporting: articles of aluminum for which the country of smelt and cast "
                             "is declared", "No change"),
    ("9903.01.17", "report", "Statistical reporting: goods shipped from Canada or Mexico, country of origin declared",
     "No change"),
    ("9903.80.01", "232", "Products of iron or steel, as provided for in U.S. note 16(b) to this subchapter",
     "The duty provided in the applicable subheading + 25%"),
    ("9903.81.91", "232d", "Derivative iron or steel articles, as provided for in U.S. note 16(m) to this subchapter",
     "The duty provided in the applicable subheading + 25% of the value of the steel content"),
    ("9903.85.01", "232", "Aluminum products, as provided for in U.S. note 19(b) to this subchapter",
     "The duty provided in the applicable subheading + 10%"),
    ("9903.85.08", "232d", "Derivative aluminum articles, as provided for in U.S. note 19(k) to this subchapter",
     "The duty provided in the applicable subheading + 10% of the value of the aluminum content"),
    ("9903.88.01", "301", "Articles the product of China, as provided for in U.S. note 20(b) to this subchapter "
                          "(List 1)", "The duty provided in the applicable subheading + 25%"),
    ("9903.88.02", "301", "Articles the product of China, as provided for in U.S. note 20(d) to this subchapter "
                          "(List 2)", "The duty provided in the applicable subheading + 25%"),
    ("9903.88.03", "301", "Articles the product of China, as provided for in U.S. note 20(f) to this subchapter "
                          "(List 3)", "The duty provided in the applicable subheading + 25%"),
    ("9903.88.15", "301", "Articles the product of China, as provided for in U.S. note 20(r) to this subchapter "
                          "(List 4A)", "The duty provided in the applicable subheading + 7.5%"),
    ("9903.88.67", "excl", "Articles the product of China, as provided for in U.S. note 20(xxx)(i) to this "
                           "subchapter (product exclusions, set A)", "The duty provided in the applicable subheading"),
    ("9903.88.68", "excl", "Articles the product of China, as provided for in U.S. note 20(xxx)(ii) to this "
                           "subchapter (product exclusions, set B)", "The duty provided in the applicable subheading"),
    ("9903.88.69", "excl", "Articles the product of China, as provided for in U.S. note 20(xxx)(iii) to this "
                           "subchapter (product exclusions, set C)", "The duty provided in the applicable subheading"),
]
SEC301 = {"9903.88.01": F("0.25"), "9903.88.02": F("0.25"), "9903.88.03": F("0.25"), "9903.88.15": F("0.075")}
SEC232 = {"9903.80.01": (F("0.25"), False), "9903.81.91": (F("0.25"), True),     # (rate, derivative article)
          "9903.85.01": (F("0.10"), False), "9903.85.08": (F("0.10"), True)}
EXCLUSIONS = {"9903.88.67", "9903.88.68", "9903.88.69"}
REPORTING = {r[0] for r in CH99_ROWS if r[1] == "report"}
REV12_EXCLUSIONS_END = date(2026, 8, 31)        # note 20(xxx): entered on or before 2026-08-31
CH99_SLOTS = 3                                  # DutyCalc 5 keeps three Chapter 99 headings per line
# ---- USTR notices ---------------------------------------------------------------------------------------------------
LIST4A_NEW_RATE, LIST4A_FROM = F("0.25"), date(2026, 8, 17)        # USTR-2026-0019 sec. 2: entered on or after
IN_TRANSIT_ENTERED_BEFORE = date(2026, 9, 14)                       # sec. 3: exported before 08-17, entered before
EXTENDED_END = date(2027, 5, 31)                                    # USTR-2026-0027 sec. 2: 9903.88.67 and .69
SET_B_END = date(2026, 9, 15)                                       # sec. 3 as amended on 2026-09-08: 9903.88.68
# ---- CBP user fees (fiscal year 2026; DutyCalc 5 still runs FY2025) --------------------------------------------------
MPF_RATE = F("0.3464") / 100
MPF_LIMITS = {"FY2026": (F("33.58"), F("651.50")), "FY2025": (F("32.71"), F("634.62"))}
HMF_RATE = F("0.125") / 100
VESSEL_MODES = {"10", "11"}

# ---- CBP certified rates (units of foreign currency per US dollar), business days only ------------------------------
FX = {}         # currency -> {date: Fraction}
FX_DAYS = {}    # currency -> sorted dates
TIES = []       # every exact half met while rounding (the generator keeps them out of the visible batch)


def set_fx(rows):
    """rows: [(date, {currency: rate string})]"""
    FX.clear()
    FX_DAYS.clear()
    for day, rates in rows:
        for cur, rate in rates.items():
            FX.setdefault(cur, {})[day] = F(rate)
    for cur, table in FX.items():
        FX_DAYS[cur] = sorted(table)


def load_fx(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append((date.fromisoformat(r.pop("date")), {k: v for k, v in r.items() if v}))
    set_fx(rows)


_HERE_FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fx_rates.csv")
if os.path.exists(_HERE_FX):
    load_fx(_HERE_FX)

_RATE_PART = re.compile(r"^(\d+(?:\.\d+)?)¢\s*(?:/(kg|doz\.)|(each))$")


def parse_rate(text):
    """'Free' | '3.9%' | '5¢/kg' | '3.4¢/kg + 2.5%' | '0.4¢ each + 4.9%' -> (ad valorem, $ per unit, unit)."""
    if text.strip().lower() == "free":
        return F(0), F(0), None
    adv, spec, unit = F(0), F(0), None
    for part in (p.strip() for p in text.split("+")):
        if part.endswith("%"):
            adv = F(part[:-1]) / 100
            continue
        m = _RATE_PART.match(part)
        if not m:
            raise ValueError(f"unreadable rate {text!r}")
        spec, unit = F(m.group(1)) / 100, {"kg": "kg", "doz.": "doz.", None: "No."}[m.group(2)]
    return adv, spec, unit


def rnd(x, unit, half_even):
    """Round a non-negative Fraction to a multiple of unit (CENT or 1)."""
    q = x / unit
    whole, rem = divmod(q.numerator, q.denominator)
    if 2 * rem == q.denominator:
        TIES.append(x)
        if not half_even or whole % 2 == 1:
            whole += 1
    elif 2 * rem > q.denominator:
        whole += 1
    return whole * unit


def fmt(x):
    cents = x * 100
    assert cents.denominator == 1 and cents >= 0, x
    cents = int(cents)
    return f"{cents // 100}.{cents % 100:02d}"


def fx_rate(cur, day, f):
    table = FX.get(cur)
    if not table:
        raise ValueError(f"no certified rates for currency {cur}")
    if day in table:
        return table[day]
    days = FX_DAYS[cur]
    if "D6_fx_next_day" in f:
        later = [x for x in days if x > day]
        if later:
            return table[later[0]]
    earlier = [x for x in days if x < day]
    if not earlier:
        raise ValueError(f"no certified rate for {cur} on or before {day.isoformat()}")
    return table[earlier[-1]]


def to_usd(amount, cur, day, f, he):
    if cur != "USD":
        amount = amount / fx_rate(cur, day, f)
    return rnd(amount, 1, he)                                   # entered values are whole dollars


_QTY = re.compile(r"^\s*(\d+(?:\.\d+)?)")


def read_quantity(text, f):
    m = _QTY.match(text or "")
    q = F(m.group(1)) if m else F(0)
    return q if "S5_qty_decimal" in f else F(q.numerator // q.denominator)


def read_ch99(text, f):
    numbers = [n.strip() for n in (text or "").split(";") if n.strip()]
    return numbers if "S1_every_ch99" in f else numbers[:CH99_SLOTS]


def rate_301(heading, exported, entered, f):
    if heading != "9903.88.15":
        return SEC301[heading]
    if "L2_rev12_301" in f or entered < LIST4A_FROM:
        return SEC301[heading]
    if "D1_no_in_transit" not in f and exported < LIST4A_FROM and entered < IN_TRANSIT_ENTERED_BEFORE:
        return SEC301[heading]
    return LIST4A_NEW_RATE


def exclusion_end(number, f):
    if "L2_rev12_301" in f:
        return REV12_EXCLUSIONS_END
    if number == "9903.88.68":
        return REV12_EXCLUSIONS_END if "D2_ignore_notice3" in f else SET_B_END
    return REV12_EXCLUSIONS_END if "D2_notice3_replaces_all" in f else EXTENDED_END


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def load(batch_dir):
    return {"entries": read_csv(os.path.join(batch_dir, "entries.csv")),
            "lines": read_csv(os.path.join(batch_dir, "lines.csv"))}


def allocate(rows, amount, total_value, f, he):
    """Spread an entry's MPF over its liable lines in proportion to value; the rounding difference goes to one line."""
    last = max(rows, key=lambda r: r["value"]) if "S4_alloc_largest" in f else rows[-1]
    given = F(0)
    for r in rows:
        if r is not last:
            r["mpf"] = rnd(amount * r["value"] / total_value, CENT, he)
            given += r["mpf"]
    last["mpf"] = amount - given


def compute(d, flags=()):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    he = "S2_half_even" in f
    by_entry = defaultdict(list)
    for ln in d["lines"]:
        by_entry[ln["entry_no"]].append(ln)
    out = []
    for e in d["entries"]:
        eno = e["entry_no"]
        exported, entered = date.fromisoformat(e["export_date"]), date.fromisoformat(e["entry_date"])
        fx_day = entered if "L3_fx_entry_date" in f else exported
        vessel = e["mode_of_transport"] in VESSEL_MODES and "D8_no_hmf" not in f
        rows = []
        for ln in sorted(by_entry.get(eno, []), key=lambda r: int(r["line_no"])):
            where = f"entry {eno} line {ln['line_no']}"
            if ln["hts_number"] not in HTS:
                raise ValueError(f"{where}: HTS number {ln['hts_number']} is not in the tariff database")
            cur = ln["currency"].upper() or "USD"
            value = to_usd(F(ln["invoice_value"]), cur, fx_day, f, he)
            adv, spec, _ = parse_rate(HTS[ln["hts_number"]][3])
            usmca = ln["spi"].upper() == "S"
            amt = {}
            if not usmca:                                       # USMCA: Special rate Free
                amt["DUTY"] = rnd(adv * value + spec * read_quantity(ln["quantity"], f), CENT, he)
            numbers = read_ch99(ln["ch99_numbers"], f)
            if not (usmca and "D5_spi_removes_ch99" in f):
                heading = next((n for n in numbers if n in SEC301), None)
                if heading and not any(n in EXCLUSIONS and entered <= exclusion_end(n, f) for n in numbers):
                    amt["S301"] = rnd(value * rate_301(heading, exported, entered, f), CENT, he)
                heading = next((n for n in numbers if n in SEC232), None)
                if heading:
                    rate, derivative = SEC232[heading]
                    base = value
                    content = ln.get("metal_content_value", "")
                    if derivative and content and "D4_232_full_value" not in f:
                        base = to_usd(F(content), cur, fx_day, f, he)
                    amt["S232"] = rnd(base * rate, CENT, he)
            liable = not usmca or "D7_no_usmca_mpf_exemption" in f
            rows.append({"line": ln["line_no"], "value": value, "liable": liable, "amt": amt,
                         "mpf": rnd(value * MPF_RATE, CENT, he) if liable else F(0),
                         "hmf": rnd(value * HMF_RATE, CENT, he) if vessel else F(0)})
        liable_rows = [r for r in rows if r["liable"]]
        entry_mpf = F(0)
        if liable_rows:
            low, high = MPF_LIMITS["FY2025" if "L1_fy2025_fees" in f else "FY2026"]
            total_value = sum(r["value"] for r in liable_rows)
            if "S3_mpf_on_total" in f:
                entry_mpf = rnd(total_value * MPF_RATE, CENT, he)
            else:
                entry_mpf = sum(r["mpf"] for r in liable_rows)
            bounded = entry_mpf < low or entry_mpf > high
            entry_mpf = min(max(entry_mpf, low), high)
            if bounded or "S3_mpf_on_total" in f:
                allocate(liable_rows, entry_mpf, total_value, f, he)
        entry_hmf = sum((r["hmf"] for r in rows), F(0))
        for r in rows:
            r["amt"]["MPF"], r["amt"]["HMF"] = r["mpf"], r["hmf"]
            for code in LINE_CODES:
                if r["amt"].get(code, 0) > 0:
                    out.append((eno, r["line"], code, fmt(r["amt"][code])))
        for code, v in (("MPF", entry_mpf), ("HMF", entry_hmf)):
            if v > 0:
                out.append((eno, "", code, fmt(v)))
    return sorted(out, key=row_order)


def row_order(row):
    eno, line, code, _ = row
    return (eno, 1, 0, ENTRY_CODES.index(code)) if line == "" else (eno, 0, int(line), LINE_CODES.index(code))


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["entry_no", "line_no", "code", "amount"])
        w.writerows(rows)
