"""Meridian's replacement rater: CPS Service Guide 2026, Meridian-CPS Agreement Amendment 3 and bulletin B-15,
with ShipRate 6's behaviour wherever those documents leave the calculation open (policy MRP-2026 1.2).

ShipRate 6 behaviour kept (established against the deployed system, not its out-of-date guide):
- each measured dimension is rounded to the nearest whole inch, a half rounding up;
- only the first four option codes of a package are read;
- a ZIP code on both delivery area lists is charged EDAS;
- the residential surcharge is charged on every package of a shipment;
- every charge is rounded to the cent half up (discounted rates, the residential surcharge, fuel).
"""
import csv
import json
import os
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal as D

CENT = D("0.01")
CODES = ["BASE", "RES", "DAS", "EDAS", "AHS", "SIG", "ASR", "SAT", "ACC", "DVC", "PEAK_RES", "PEAK_AHS", "FUEL"]

# Agreement Amendment 3 (effective 2026-11-16)
DISCOUNT = {"GND_LOW": D("0.30"), "GND_HIGH": D("0.35"), "2DA": D("0.22"), "NDA": D("0.27")}
MIN_NET = {"GND": D("9.25"), "2DA": D("18.40"), "NDA": D("24.10")}
RES_DISCOUNT = D("0.40")
FUEL_DISCOUNT = D("0.10")
DIM_DIVISOR = {"GND": 166, "2DA": 139, "NDA": 139}
# CPS Service Guide 2026
RESIDENTIAL = {"GND": D("5.85"), "AIR": D("6.20")}
AREA = {"DAS": (D("4.20"), D("5.60")), "EDAS": (D("5.15"), D("7.40"))}     # (commercial, residential)
AHS_OVERWEIGHT, AHS_DIMENSIONS = D("27.50"), D("18.75")
PRICE = {"SIG": D("6.95"), "ASR": D("8.15"), "SAT": D("16.00"), "ACC": D("21.00")}
DECLARED_VALUE_PER_100 = D("1.15")
# Bulletin B-15 replaces B-14 section 2 (residential peak); B-14 section 3 (additional handling peak) stays in force
PEAK_TO = date(2027, 1, 17)
RES_PEAK_FROM, PEAK_RESIDENTIAL = date(2026, 11, 30), {"GND": D("1.10"), "AIR": D("1.45")}
AHS_PEAK_FROM, PEAK_AHS = date(2026, 11, 23), D("6.00")


def read_csv(path):
    with open(path, newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def half_up(x):
    return x.quantize(CENT, ROUND_HALF_UP)


def ceiling(x):
    return int(x.to_integral_value(ROUND_CEILING))


def run(batch_dir):
    with open(os.path.join(batch_dir, "batch.json")) as f:
        origin3 = json.load(f)["origin_zip"][:3]
    tables = os.path.join(batch_dir, "tables")
    list_rate = {(r["service"], int(r["zone"]), int(r["weight_lb"])): D(r["list_rate"])
                 for r in read_csv(os.path.join(tables, "rates.csv"))}
    chart = [(int(r["dest_zip3_low"]), int(r["dest_zip3_high"]), int(r["zone"]))
             for r in read_csv(os.path.join(tables, "zones.csv")) if r["origin_zip3"] == origin3]
    area_of = defaultdict(set)
    for r in read_csv(os.path.join(tables, "areas.csv")):
        area_of[r["zip5"]].add(r["area"].upper())
    fuel = sorted((date.fromisoformat(r["effective_date"]), D(r["ground_pct"]), D(r["air_pct"]))
                  for r in read_csv(os.path.join(tables, "fuel.csv")))

    rows = []
    for p in read_csv(os.path.join(batch_dir, "packages.csv")):
        svc = p["service"].upper()
        family = "GND" if svc == "GND" else "AIR"
        residential = p["residential"].upper() == "Y"
        shipped = date.fromisoformat(p["ship_date"])
        tendered = shipped + timedelta(days=1) if shipped.isoweekday() == 7 else shipped   # no Sunday pickups
        d3 = int(p["dest_zip"][:3])
        zone = next(z for lo, hi, z in chart if lo <= d3 <= hi)

        sides = sorted((int(D(p[k]).quantize(D(1), ROUND_HALF_UP)) for k in ("length_in", "width_in", "height_in")),
                       reverse=True)
        actual = ceiling(D(p["weight_lb"]))
        cube = sides[0] * sides[1] * sides[2]
        dimensional = -(-cube // DIM_DIVISOR[svc])
        billable = min(150, max(actual, dimensional))

        rate = DISCOUNT[("GND_LOW" if zone <= 4 else "GND_HIGH") if svc == "GND" else svc]
        charge = {"BASE": max(half_up(list_rate[(svc, zone, billable)] * (1 - rate)), MIN_NET[svc])}
        if residential:
            charge["RES"] = half_up(RESIDENTIAL[family] * (1 - RES_DISCOUNT))
        areas = area_of.get(p["dest_zip"], set())
        if areas:
            kind = "EDAS" if "EDAS" in areas else "DAS"
            charge[kind] = AREA[kind][1 if residential else 0]
        if actual > 50:
            charge["AHS"] = AHS_OVERWEIGHT
        elif sides[0] > 48 or sides[1] > 30:
            charge["AHS"] = AHS_DIMENSIONS
        options = [c.strip().upper() for c in p["options"].split(";") if c.strip()][:4]
        if "ASR" in options:
            charge["ASR"] = PRICE["ASR"]
        elif "SIG" in options:
            charge["SIG"] = PRICE["SIG"]
        if "SAT" in options and svc != "GND":
            charge["SAT"] = PRICE["SAT"]
        if "ACC" in options:
            charge["ACC"] = PRICE["ACC"]
        if p["declared_value"] and D(p["declared_value"]) > 100:
            charge["DVC"] = ceiling((D(p["declared_value"]) - 100) / 100) * DECLARED_VALUE_PER_100
        if residential and RES_PEAK_FROM <= tendered <= PEAK_TO:
            charge["PEAK_RES"] = PEAK_RESIDENTIAL[family]
        if "AHS" in charge and AHS_PEAK_FROM <= tendered <= PEAK_TO:
            charge["PEAK_AHS"] = PEAK_AHS
        week = [r for r in fuel if r[0] <= tendered][-1]
        pct = (week[1] if family == "GND" else week[2]) * (1 - FUEL_DISCOUNT)
        fuel_base = sum(v for k, v in charge.items() if k not in ("DVC", "ACC"))
        charge["FUEL"] = half_up(fuel_base * pct / 100)
        for code in CODES:
            if code in charge and charge[code] > 0:
                rows.append((p["shipment_id"], p["package_no"], code, f"{charge[code]:.2f}"))
    return sorted(rows)


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shipment_id", "package_no", "charge_code", "amount"])
        w.writerows(rows)
