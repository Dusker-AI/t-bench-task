"""Reference model for parcel-rate-cutover: CPS tariff + Meridian-CPS Agreement + bulletins + ShipRate 6 behaviour.

compute(batch, flags) returns sorted charge lines (shipment_id, package_no, charge_code, amount) as strings.
- no flags                -> the correct replacement rater (must equal solution/rater);
- LEGACY flags            -> ShipRate 6 as deployed (Amendment 2 values, bulletin B-14 only); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date ShipRate guide or a natural
                             reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction); every charge is rounded to the cent once.
"""
import csv
import json
import math
import os
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction as F

LEGACY = {  # ShipRate 6 is still configured for Agreement Amendment 2 and has bulletin B-14 loaded (not B-15)
    "P1_a2_discounts": "Amendment 2 discounts: GND 28% (zones 2-4) / 32% (5-8), 2DA 20%, NDA 25%",
    "P2_a2_minimums": "Amendment 2 minimum net charges: GND $8.95, 2DA $17.80, NDA $23.40",
    "P3_a2_res_discount": "residential surcharge discount 25% (Amendment 3: 40%)",
    "P4_divisor_139": "DIM divisor 139 for every service (Amendment 3: 166 for Ground)",
    "P5_no_fuel_discount": "no fuel discount (Amendment 3: 10% off the published percentage)",
    "P6_b14_peak": "peak surcharges per B-14: from 2026-11-23, residential GND $0.95, none for air "
                   "(B-15 replaced this: from 2026-11-30, residential GND $1.10 and air $1.45)",
}
GUIDE = {  # what the ShipRate 6 guide says the system does (it doesn't)
    "S1_all_options": "every option code on the package is read (system: only the first four codes)",
    "S2_dims_up": "each dimension rounded up to the next inch (system: nearest inch, a half rounds up)",
    "S3_tie_das": "a ZIP on both area lists is charged DAS (system: EDAS)",
    "S5_half_even": "amounts rounded half to even (system: half up)",
    "S7_res_once": "residential surcharge once per shipment (system: on every package)",
}
OTHER = {  # natural readings that differ from the documents or the deployed system
    "S2_dims_half_even": "dimensions to the nearest inch with halves to even",
    "T1_ship_date": "fuel week and peak period taken from the ship date even on a Sunday (tariff: tendered Monday)",
    "T2_sig_with_asr": "SIG charged as well as ASR (tariff: ASR only)",
    "T3_dv_full_hundreds": "declared value charged per full $100 only (tariff: per $100 or portion)",
    "T4_fuel_on_all": "fuel applied to every charge (tariff: not to DVC or ACC)",
    "T5_b15_replaces_all": "B-15 read as replacing all of B-14, so the AHS peak also starts 2026-11-30 "
                           "(B-15 replaces only B-14 section 2; the AHS peak still starts 2026-11-23)",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
CODES = ["BASE", "RES", "DAS", "EDAS", "AHS", "SIG", "ASR", "SAT", "ACC", "DVC", "PEAK_RES", "PEAK_AHS", "FUEL"]

# ---- CPS Service Guide 2026 (tariff) --------------------------------------------------------------------------
RES_LIST = {"GND": F("5.85"), "AIR": F("6.20")}
AREA = {("DAS", False): F("4.20"), ("DAS", True): F("5.60"), ("EDAS", False): F("5.15"), ("EDAS", True): F("7.40")}
AHS_WEIGHT, AHS_DIMS = F("27.50"), F("18.75")
OPTION_PRICE = {"SIG": F("6.95"), "ASR": F("8.15"), "SAT": F("16.00"), "ACC": F("21.00")}
DV_PER_100 = F("1.15")
MAX_WEIGHT = 150
OPTION_SLOTS = 4                                    # ShipRate 6 keeps four option codes per package
# ---- Agreement Amendment 3 (current) and Amendment 2 (ShipRate's configuration) ------------------------------
DISC = {"A3": {("GND", "low"): F("0.30"), ("GND", "high"): F("0.35"), "2DA": F("0.22"), "NDA": F("0.27")},
        "A2": {("GND", "low"): F("0.28"), ("GND", "high"): F("0.32"), "2DA": F("0.20"), "NDA": F("0.25")}}
MINIMUM = {"A3": {"GND": F("9.25"), "2DA": F("18.40"), "NDA": F("24.10")},
           "A2": {"GND": F("8.95"), "2DA": F("17.80"), "NDA": F("23.40")}}
RES_DISC = {"A3": F("0.40"), "A2": F("0.25")}
FUEL_DISC = {"A3": F("0.10"), "A2": F(0)}
# ---- Bulletins: B-14 sets two peak surcharges; B-15 replaces only its residential section ----------------------
PEAK_END = date(2027, 1, 17)
PEAK_RES = {"B15": (date(2026, 11, 30), {"GND": F("1.10"), "AIR": F("1.45")}),
            "B14": (date(2026, 11, 23), {"GND": F("0.95"), "AIR": F(0)})}
PEAK_AHS_START, PEAK_AHS_AMOUNT = date(2026, 11, 23), F("6.00")       # B-14 section 3, still in force


def read_csv(path):
    with open(path, newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def load(batch_dir):
    with open(os.path.join(batch_dir, "batch.json")) as f:
        batch = json.load(f)
    rates = {}
    for r in read_csv(os.path.join(batch_dir, "tables", "rates.csv")):
        rates[(r["service"], int(r["zone"]), int(r["weight_lb"]))] = F(r["list_rate"])
    zones = [(r["origin_zip3"], int(r["dest_zip3_low"]), int(r["dest_zip3_high"]), int(r["zone"]))
             for r in read_csv(os.path.join(batch_dir, "tables", "zones.csv"))]
    areas = defaultdict(set)
    for r in read_csv(os.path.join(batch_dir, "tables", "areas.csv")):
        areas[r["zip5"]].add(r["area"].upper())
    fuel = sorted((date.fromisoformat(r["effective_date"]), F(r["ground_pct"]), F(r["air_pct"]))
                  for r in read_csv(os.path.join(batch_dir, "tables", "fuel.csv")))
    return {"batch": batch, "packages": read_csv(os.path.join(batch_dir, "packages.csv")),
            "rates": rates, "zones": zones, "areas": areas, "fuel": fuel}


def money(x, half_even=False):
    """Round a non-negative Fraction of dollars to cents."""
    cents = x * 100
    whole, rem = divmod(cents.numerator, cents.denominator)
    twice = 2 * rem
    if twice > cents.denominator or (twice == cents.denominator and (not half_even or whole % 2 == 1)):
        whole += 1
    return F(whole, 100)


def fmt(x):
    cents = int(x * 100)
    return f"{cents // 100}.{cents % 100:02d}"


def round_dim(x, f):
    if "S2_dims_up" in f:
        return math.ceil(x)
    if "S2_dims_half_even" in f:
        return int(money(x / 100, half_even=True) * 100)          # nearest whole inch, ties to even
    return math.floor(x + F(1, 2))                              # nearest whole inch, a half rounds up


def zone_of(zones, origin_zip, dest_zip):
    o, d3 = origin_zip[:3], int(dest_zip[:3])
    for oz, lo, hi, zone in zones:
        if oz == o and lo <= d3 <= hi:
            return zone
    raise ValueError(f"no zone for {origin_zip} -> {dest_zip}")


def compute(d, flags=()):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    he = "S5_half_even" in f
    agr = "A2" if "P1_a2_discounts" in f else "A3"
    mins = MINIMUM["A2" if "P2_a2_minimums" in f else "A3"]
    res_disc = RES_DISC["A2" if "P3_a2_res_discount" in f else "A3"]
    fuel_disc = FUEL_DISC["A2" if "P5_no_fuel_discount" in f else "A3"]
    res_start, res_peak = PEAK_RES["B14" if "P6_b14_peak" in f else "B15"]
    ahs_start = date(2026, 11, 30) if "T5_b15_replaces_all" in f else PEAK_AHS_START
    origin = d["batch"]["origin_zip"]
    first_pkg = {}
    for p in d["packages"]:                                     # first package listed for each shipment
        first_pkg.setdefault(p["shipment_id"], p["package_no"])
    out = []
    for p in d["packages"]:
        sid, pno, svc = p["shipment_id"], p["package_no"], p["service"].upper()
        group = "GND" if svc == "GND" else "AIR"
        residential = p["residential"].upper() == "Y"
        ship = date.fromisoformat(p["ship_date"])
        tender = ship + timedelta(days=1) if ship.weekday() == 6 and "T1_ship_date" not in f else ship
        zone = zone_of(d["zones"], origin, p["dest_zip"])
        # ---- billable weight ----------------------------------------------------------------------------------
        dims = sorted((round_dim(F(p[k]), f) for k in ("length_in", "width_in", "height_in")), reverse=True)
        actual = math.ceil(F(p["weight_lb"]))
        divisor = 166 if svc == "GND" and "P4_divisor_139" not in f else 139
        dim_weight = math.ceil(F(dims[0] * dims[1] * dims[2], divisor))
        billable = min(MAX_WEIGHT, max(actual, dim_weight))
        # ---- transportation ---------------------------------------------------------------------------------------
        disc = DISC[agr][(svc, "low" if zone <= 4 else "high")] if svc == "GND" else DISC[agr][svc]
        base = money(d["rates"][(svc, zone, billable)] * (1 - disc), he)
        lines = {"BASE": max(base, mins[svc])}
        # ---- surcharges -------------------------------------------------------------------------------------------
        res_here = residential and ("S7_res_once" not in f or pno == first_pkg[sid])
        if res_here:
            lines["RES"] = money(RES_LIST[group] * (1 - res_disc), he)
        kinds = d["areas"].get(p["dest_zip"], set())
        if kinds:
            kind = "DAS" if ("S3_tie_das" in f and "DAS" in kinds) or kinds == {"DAS"} else "EDAS"
            lines[kind] = AREA[(kind, residential)]
        if actual > 50:
            lines["AHS"] = AHS_WEIGHT
        elif dims[0] > 48 or dims[1] > 30:
            lines["AHS"] = AHS_DIMS
        codes = [c.strip().upper() for c in p["options"].split(";") if c.strip()]
        if "S1_all_options" not in f:
            codes = codes[:OPTION_SLOTS]
        if "ASR" in codes:
            lines["ASR"] = OPTION_PRICE["ASR"]
        if "SIG" in codes and ("ASR" not in codes or "T2_sig_with_asr" in f):
            lines["SIG"] = OPTION_PRICE["SIG"]
        if "SAT" in codes and svc != "GND":
            lines["SAT"] = OPTION_PRICE["SAT"]
        if "ACC" in codes:
            lines["ACC"] = OPTION_PRICE["ACC"]
        dv = F(p["declared_value"]) if p["declared_value"] else F(0)
        if dv > 100:
            units = math.floor((dv - 100) / 100) if "T3_dv_full_hundreds" in f else math.ceil((dv - 100) / 100)
            if units:
                lines["DVC"] = units * DV_PER_100
        if res_here and res_peak[group] and res_start <= tender <= PEAK_END:
            lines["PEAK_RES"] = res_peak[group]
        if "AHS" in lines and ahs_start <= tender <= PEAK_END:
            lines["PEAK_AHS"] = PEAK_AHS_AMOUNT
        # ---- fuel ---------------------------------------------------------------------------------------------------
        row = [r for r in d["fuel"] if r[0] <= tender][-1]
        pct = (row[1] if group == "GND" else row[2]) * (1 - fuel_disc)
        fuel_base = sum(v for k, v in lines.items() if "T4_fuel_on_all" in f or k not in ("DVC", "ACC"))
        lines["FUEL"] = money(fuel_base * pct / 100, he)
        for code in CODES:
            if code in lines and lines[code] > 0:
                out.append((sid, pno, code, fmt(lines[code])))
    return sorted(out)


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["shipment_id", "package_no", "charge_code", "amount"])
        w.writerows(rows)
