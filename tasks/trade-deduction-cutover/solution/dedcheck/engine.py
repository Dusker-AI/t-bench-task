"""Brightwater's replacement deduction engine: BWP-DED-2026 (the Customer Trade Agreement standard terms with
Amendments 1 and 2, the retailer's schedule, deal sheets and deal amendments, the item master and price list, and
the Deduction Policy Notes), with ClaimLedger 5's behaviour wherever those documents leave a detail open
(BWP-DED-2026 1.2).

ClaimLedger 5 behaviour kept (established against the deployed system, not its out-of-date guide):
- a claim is validated against the first five deal numbers it lists (split on semicolons and commas); deal numbers
  listed after the fifth are not read, so the part of the claim they would support is disputed;
- an item code keeps its digits only; 14 digits are a case GTIN, 13 digits starting with 0 are an EAN-13 of a UPC-A,
  12 digits are a UPC-A, and 11 digits are a UPC-A without its check digit;
- each deal line's allowable amount is rounded half up to the cent (the backup rows are summed exactly first);
- the claimed amount is applied to the deal lines in the order the claim lists them, each up to its allowable;
- deal caps are drawn down by the applied amounts, claim by claim in claim-file order.
"""
import csv
import json
import os
import re
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal as D, getcontext

getcontext().prec = 60
HERE = os.path.dirname(os.path.abspath(__file__))
CENT, ZERO = D("0.01"), D("0.00")
READ_DEALS = 5

# Customer Trade Agreement, standard terms (2024 edition) 4.3; Amendment 1 section 2 (claims received from 2026-08-17)
FILING_WINDOW = [(date(2026, 8, 17), 90), (date(1900, 1, 1), 120)]
# Clause 5.3; Amendment 2 (replacing Amendment 1 section 3 before it took effect), claims received from 2026-10-01
TOLERANCE = [(date(2026, 10, 1), D("15.00")), (date(1900, 1, 1), D("25.00"))]


def table(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def day_of(text):
    return date.fromisoformat(text.strip()[:10])


def amount_of(text):
    t = re.sub(r"[\s$,]", "", text or "")
    return D(t) if t else ZERO


def dated(schedule, day):
    return next(value for start, value in schedule if day >= start)


def cent(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def deal_number(text):
    return re.sub(r"\s+", "", text or "").upper()


class Master:
    """Brightwater's item master and price list, copied into the package."""

    def __init__(self):
        self.code, self.pack, self.prices = {}, {}, defaultdict(list)
        for row in table(os.path.join(HERE, "BWP_Item_Master.csv")):
            item = row["item_no"].upper()
            self.code[("UPC", row["unit_upc"])] = item
            self.code[("UPC11", row["unit_upc"][:11])] = item
            self.code[("GTIN", row["case_gtin"])] = item
            self.pack[item] = int(row["case_pack"])
        for row in table(os.path.join(HERE, "BWP_Price_List_2026.csv")):
            self.prices[row["item_no"].upper()].append((day_of(row["effective_from"]), D(row["list_price_case"])))
        for versions in self.prices.values():
            versions.sort(reverse=True)

    def item(self, raw):
        digits = "".join(ch for ch in raw if ch.isdigit())
        if len(digits) == 14:
            return self.code.get(("GTIN", digits))
        if len(digits) == 13 and digits[0] == "0":
            digits = digits[1:]
        if len(digits) == 12:
            return self.code.get(("UPC", digits))
        if len(digits) == 11:
            return self.code.get(("UPC11", digits))
        return None

    def list_price(self, item, day):
        return next(price for start, price in self.prices[item] if start <= day)


class Deal:
    def __init__(self, row, items, amendments):
        self.number = deal_number(row["deal_no"])
        self.retailer = (row.get("retailer_id") or "").strip().upper()
        self.kind = row["deal_type"].strip().upper()
        self.rate = amount_of(row["rate"])
        self.start, self.end = day_of(row["start_date"]), day_of(row["end_date"])
        self.items = items
        self.new_rates = []
        for effective, _, term, value in sorted(amendments):
            if term == "RATE":
                self.new_rates.append((effective, amount_of(value)))
            elif term == "END_DATE":
                self.end = day_of(value)
        self.new_rates.sort(key=lambda x: x[0])
        cap = (row.get("cap") or "").strip()
        self.cap_left = None if not cap else max(ZERO, amount_of(cap) - amount_of(row.get("settled_to_date")))

    def rate_on(self, day):
        rate = self.rate
        for effective, value in self.new_rates:
            if effective <= day:
                rate = value
        return rate

    def in_period(self, day):
        return self.start <= day <= self.end

    def earned(self, claim, master):
        if self.kind == "LUMP_SUM":
            return self.rate if self.number in claim.proved else ZERO
        total = ZERO
        if self.kind == "SCAN":
            for row in claim.scan:
                item, day = master.item(row["upc"]), day_of(row["scan_date"])
                if item in self.items and self.in_period(day):
                    total += amount_of(row["units"]) * self.rate_on(day)
            return total
        for row in claim.ships:
            item, day = master.item(row["item_code"]), day_of(row["ship_date"])
            if item not in self.items or not self.in_period(day):
                continue
            qty = amount_of(row["qty"])
            if (row.get("uom") or "CS").strip().upper() == "EA":
                qty = D(int(qty) // master.pack[item])          # whole cases at the item master's case pack
            if self.kind == "BILLBACK":
                total += qty * self.rate_on(day)
            else:
                total += qty * master.list_price(item, day) * self.rate_on(day) / 100
        return total


class Claim:
    def __init__(self, row, fallback_retailer):
        self.id = row["claim_id"].strip()
        self.retailer = (row.get("retailer_id") or fallback_retailer).strip()
        self.received = day_of(row["received_date"])
        self.claimed = cent(amount_of(row["claimed_amount"]))
        listed = [deal_number(x) for x in re.split(r"[;,]", row.get("deal_refs") or "")]
        self.read = []
        for number in [x for x in listed if x][:READ_DEALS]:
            if number not in self.read:
                self.read.append(number)
        self.scan, self.ships, self.proved = [], [], set()


def settle(claim, deals, master):
    window, tolerance = dated(FILING_WINDOW, claim.received), dated(TOLERANCE, claim.received)
    lines = []
    for number in claim.read:
        deal = deals.get(number)
        allowable = ZERO
        mine = deal is not None and deal.retailer in ("", claim.retailer.upper())
        if mine and claim.received <= deal.end + timedelta(days=window):
            allowable = cent(deal.earned(claim, master))
        if deal is not None and deal.cap_left is not None:
            allowable = min(allowable, deal.cap_left)
        lines.append([number, deal, allowable, ZERO])
    left = claim.claimed
    for line in lines:
        line[3] = min(left, line[2])
        left -= line[3]
        if line[1] is not None and line[1].cap_left is not None:
            line[1].cap_left -= line[3]
    allowed = sum((line[2] for line in lines), ZERO)
    applied = sum((line[3] for line in lines), ZERO)
    short = claim.claimed - applied
    written_off = ZERO
    if short <= 0:
        reason, approved = "AP", claim.claimed
    elif allowed > 0 and short <= tolerance:
        reason, approved, written_off = "WO", claim.claimed, short
    elif allowed == 0:
        reason, approved = "NV", ZERO
    else:
        reason, approved = "OA", applied
    return {"claim_id": claim.id, "retailer_id": claim.retailer, "claimed": f"{claim.claimed:.2f}",
            "approved": f"{approved:.2f}", "disputed": f"{claim.claimed - approved:.2f}",
            "written_off": f"{written_off:.2f}", "reason": reason,
            "deals": [{"deal_no": n, "allowable": f"{a:.2f}", "applied": f"{x:.2f}"} for n, _, a, x in lines]}


def run(root):
    with open(os.path.join(root, "batch.json")) as f:
        batch = json.load(f)

    def rows(key):
        out = []
        for path in batch.get(key) or []:
            out += table(os.path.join(root, path))
        return out
    master = Master()
    items = defaultdict(set)
    for row in table(os.path.join(root, "deal_items.csv")):
        items[deal_number(row["deal_no"])].add(row["item_no"].upper())
    amendments = defaultdict(list)
    for seq, row in enumerate(table(os.path.join(root, "deal_amendments.csv"))):
        amendments[deal_number(row["deal_no"])].append((day_of(row["effective_date"]), seq,
                                                        row["term"].strip().upper(), row["new_value"]))
    deals = {}
    for row in table(os.path.join(root, "deals.csv")):
        number = deal_number(row["deal_no"])
        if number and number not in deals:
            deals[number] = Deal(row, items[number], amendments[number])
    claims = [Claim(row, batch["retailer_id"]) for row in rows("claim_files")]
    by_id = {}
    for c in claims:
        by_id.setdefault(c.id, c)
    for row in rows("scan_files"):
        if row["claim_id"].strip() in by_id:
            by_id[row["claim_id"].strip()].scan.append(row)
    for row in rows("shipment_files"):
        if row["claim_id"].strip() in by_id:
            by_id[row["claim_id"].strip()].ships.append(row)
    for row in rows("proof_files"):
        if row["claim_id"].strip() in by_id:
            by_id[row["claim_id"].strip()].proved.add(deal_number(row["deal_no"]))
    results = [settle(c, deals, master) for c in claims]
    totals = {}
    for r in results:
        t = totals.setdefault(r["retailer_id"], [0, ZERO, ZERO, ZERO, ZERO])
        t[0] += 1
        for k, field in enumerate(("claimed", "approved", "disputed", "written_off"), 1):
            t[k] += D(r[field])
    retailers = [{"retailer_id": rid, "claims": t[0], "claimed": f"{t[1]:.2f}", "approved": f"{t[2]:.2f}",
                  "disputed": f"{t[3]:.2f}", "written_off": f"{t[4]:.2f}"} for rid, t in sorted(totals.items())]
    return {"batch_id": batch["batch_id"], "claims": results, "retailers": retailers}


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
