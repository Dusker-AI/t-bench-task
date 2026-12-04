"""Larkspur's replacement claim auditor: LHP-RX-2026 (Plan Design Summary 2026, Amendments 1-3, LHP Formulary 2026,
Network Pricing Schedule 2026, Compound Policy), with RxAdjudicate 4's behaviour wherever those documents leave a
detail open (LHP-RX-2026 1.2).

RxAdjudicate 4 behaviour kept (established against the deployed system, not its out-of-date guide):
- claims update the member accumulators in claim-file order;
- only the first five ingredient records of a compound are read;
- a U&C of 0.00 is treated as not submitted; when U&C is the lowest price, the ingredient cost is the U&C and the
  dispensing fee is 0.00;
- amounts are rounded to the cent half up (each ingredient cost, the MAC cost, coinsurance before its min/max);
- a quantity limit counts paid fills from 30 days before the fill date through the fill date.
"""
import csv
import json
import os
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
CENT, ZERO = D("0.01"), D("0.00")

DEDUCTIBLE, OOP_MAXIMUM = D("300.00"), D("2800.00")
COPAYS = {1: D("5.00"), 2: D("42.00")}                         # Amendment 3 (replaces Amendment 1 section 2)
COINS = {3: (D("0.30"), D("40"), D("90")),                      # base plan design
         4: (D("0.40"), D("60"), D("175")),                     # maximum from Amendment 1 section 3
         5: (D("0.25"), D("100"), D("300"))}                    # maximum from Amendment 1 section 3
AMENDMENT_2_FROM = date(2026, 11, 1)
DISCOUNT = {("RETAIL", "B"): D("0.17"), ("RETAIL", "G"): D("0.78"), ("MAIL", "B"): D("0.22"),
            ("MAIL", "G"): D("0.82"), ("SPECIALTY", "B"): D("0.16"), ("SPECIALTY", "G"): D("0.75")}
DISPENSING_FEE = {("RETAIL", "B"): D("1.25"), ("RETAIL", "G"): D("1.75"), ("MAIL", "B"): ZERO,
                  ("MAIL", "G"): ZERO, ("SPECIALTY", "B"): D("7.50"), ("SPECIALTY", "G"): D("7.50")}
COMPOUND_FEE = D("12.00")


def cents(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def rows_of(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


class Formulary:
    def __init__(self):
        self.rows = {(r["gpi"], r["brand_generic"]): r for r in rows_of(os.path.join(HERE, "formulary.csv"))}
        self.retier = {(r["gpi"], r["brand_generic"]): int(r["new_tier"])
                       for r in rows_of(os.path.join(HERE, "amendment2.csv"))}

    def tier(self, gpi, bg, filled):
        row = self.rows.get((gpi, bg))
        if row is None:
            return None
        if filled >= AMENDMENT_2_FROM and (gpi, bg) in self.retier:
            return self.retier[(gpi, bg)]
        return int(row["tier"])


class Pricing:
    def __init__(self, tables, channel):
        self.channel = channel
        self.ndc = {r["ndc"]: r for r in rows_of(os.path.join(tables, "price_file.csv"))}
        lists = defaultdict(dict)
        starts = {}
        for r in rows_of(os.path.join(tables, "mac_list.csv")):
            lists[r["mac_list"]][r["gpi"]] = D(r["mac_unit_price"])
            starts[r["mac_list"]] = date.fromisoformat(r["effective_date"])
        self.mac_lists = sorted((starts[n], lists[n]) for n in lists)

    def mac(self, gpi, filled):
        current = None
        for start, prices in self.mac_lists:
            if start <= filled:
                current = prices
        return None if current is None else current.get(gpi)

    def cost(self, ndc, qty, filled):
        item = self.ndc[ndc]
        bg = item["brand_generic"].upper()
        awp_cost = cents(D(item["awp_unit_price"]) * qty * (1 - DISCOUNT[(self.channel, bg)]))
        mac = self.mac(item["gpi"], filled) if bg == "G" else None
        return awp_cost if mac is None else min(awp_cost, cents(mac * qty))


class Member:
    def __init__(self, deductible_met, oop_met):
        self.deductible_met, self.oop_met = deductible_met, oop_met
        self.paid = []                                           # (gpi, fill date, quantity)

    def quantity_in_window(self, gpi, filled):
        return sum((q for g, day, q in self.paid if g == gpi and 0 <= (filled - day).days <= 30), ZERO)

    def has_prerequisite(self, gpis, filled):
        return any(g in gpis and 0 <= (filled - day).days <= 180 for g, day, _ in self.paid)


def multiplier(channel, days):
    if days <= 34:
        return 1
    if channel == "MAIL":
        return 2
    return 2 if days <= 60 else 3


def run(batch_dir):
    with open(os.path.join(batch_dir, "batch.json")) as f:
        channel = json.load(f)["channel"].strip().upper()
    formulary = Formulary()
    pricing = Pricing(os.path.join(batch_dir, "tables"), channel)
    members = {}
    for r in rows_of(os.path.join(batch_dir, "accumulators.csv")):
        members[r["member_id"]] = Member(D(r["deductible_met"] or "0"), D(r["oop_met"] or "0"))
    for h in rows_of(os.path.join(batch_dir, "history.csv")):
        item = pricing.ndc.get(h["ndc"])
        if item:
            members.setdefault(h["member_id"], Member(ZERO, ZERO)).paid.append(
                (item["gpi"], date.fromisoformat(h["fill_date"]), D(h["quantity"])))
    ingredients = defaultdict(list)
    for r in rows_of(os.path.join(batch_dir, "compounds.csv")):
        ingredients[r["claim_id"]].append((r["ndc"], D(r["quantity"])))

    results = []
    for claim in rows_of(os.path.join(batch_dir, "claims.csv")):          # claim-file order
        member = members.setdefault(claim["member_id"], Member(ZERO, ZERO))
        outcome = adjudicate(claim, member, formulary, pricing, ingredients, channel)
        if isinstance(outcome, str):
            results.append((claim["claim_id"], "0.00", "0.00", "0.00", "0.00", "0.00", outcome))
        else:
            results.append((claim["claim_id"], *(f"{v:.2f}" for v in outcome), ""))
    return results


def adjudicate(claim, member, formulary, pricing, ingredients, channel):
    filled, qty, days = date.fromisoformat(claim["fill_date"]), D(claim["quantity"]), int(claim["days_supply"])
    generic = None
    gpi = None
    if claim["compound_code"] == "2":
        records = ingredients.get(claim["claim_id"], [])[:5]
        if any(ndc not in pricing.ndc for ndc, _ in records):
            return "70"
        ingredient = sum((pricing.cost(ndc, q, filled) for ndc, q in records), ZERO)
        fee = DISPENSING_FEE[(channel, "G")] + COMPOUND_FEE
        tier = 3
    else:
        item = pricing.ndc.get(claim["ndc"])
        if item is None:
            return "70"
        gpi, bg = item["gpi"], item["brand_generic"].upper()
        tier = formulary.tier(gpi, bg, filled)
        if tier is None:
            return "70"
        row = formulary.rows[(gpi, bg)]
        if row["prior_auth"] == "Y" and not claim["prior_auth"]:
            return "75"
        steps = {g for g in row["step_prerequisites"].split(";") if g}
        if steps and not member.has_prerequisite(steps, filled):
            return "608"
        if row["ql_quantity"] and member.quantity_in_window(gpi, filled) + qty > D(row["ql_quantity"]):
            return "76"
        ingredient = pricing.cost(claim["ndc"], qty, filled)
        fee = DISPENSING_FEE[(channel, bg)]
        if bg == "B" and (claim["daw_code"] or "0") == "2":
            generic_tier, mac = formulary.tier(gpi, "G", filled), pricing.mac(gpi, filled)
            if generic_tier is not None and mac is not None:
                generic = (generic_tier, cents(mac * qty))

    uc = D(claim["usual_customary"]) if claim["usual_customary"] else ZERO
    if uc > 0 and uc < ingredient + fee:
        ingredient, fee = uc, ZERO
    allowed = ingredient + fee

    penalty = ZERO
    if generic:
        tier, generic_cost = generic
        penalty = max(ZERO, ingredient - generic_cost)
    base = allowed - penalty
    n = multiplier(channel, days)
    deductible_left = max(ZERO, DEDUCTIBLE - member.deductible_met)
    oop_left = max(ZERO, OOP_MAXIMUM - member.oop_met)

    deductible = min(deductible_left, base) if tier >= 3 else ZERO
    remainder = base - deductible
    if tier in COPAYS:
        share = min(COPAYS[tier] * n, remainder)
    else:
        rate, minimum, maximum = COINS[tier]
        coinsurance = cents(rate * remainder)
        coinsurance = min(max(coinsurance, minimum * n), maximum * n)
        share = min(coinsurance, remainder)
    deductible = min(deductible, oop_left)
    share = min(share, oop_left - deductible)

    member.deductible_met += deductible
    member.oop_met += deductible + share
    if gpi:
        member.paid.append((gpi, filled, qty))
    copay = share + penalty
    return ingredient, fee, deductible, copay, allowed - deductible - copay


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["claim_id", "ingredient_cost", "dispensing_fee", "deductible", "copay", "plan_paid",
                     "reject_code"])
        w.writerows(rows)
