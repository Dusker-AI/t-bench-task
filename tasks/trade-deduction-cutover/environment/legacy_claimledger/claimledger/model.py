"""Reference model for trade-deduction-cutover: BWP-DED-2026 documents + ClaimLedger 5 behaviour.

compute(d, flags) returns the settlement of one deduction batch (the file of BWP-DED-2026 section 3).
- no flags                -> the correct replacement (must equal solution/dedcheck);
- LEGACY flags            -> ClaimLedger 5 as deployed (profile BRIGHTWATER-2026); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date ClaimLedger 5 guide or a
                             natural reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction). The documents' tables (item master, price list) are read from reference.json.
"""
import csv
import json
import os
import re
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction as F

LEGACY = {  # ClaimLedger 5's BRIGHTWATER-2026 profile was last updated in April 2026
    "P1_2024_terms": "the filing window and write-off tolerance of the 2024 standard terms for every claim: 120 days "
                     "and USD 25.00 (Amendment 1 s.2: 90 days for claims received from 2026-08-17; Amendment 2: "
                     "USD 15.00 for claims received from 2026-10-01)",
    "P2_no_amendments": "deal amendments (deal_amendments.csv) are not applied: every deal at its deal-sheet rate "
                        "and performance period",
    "P3_old_prices": "percentage deals priced from the 2026-01-05 price list for every ship date (the 2026-09-07 "
                     "list prices apply to cases shipped from 2026-09-07)",
}
GUIDE = {  # what the ClaimLedger 5 guide says the system does (it doesn't)
    "S1_all_deals": "every deal referenced on a claim is validated (system: only the first five deal numbers the "
                    "claim lists are read; later ones are ignored; the guide is silent on how many are read)",
    "S2_pro_rata": "the claimed amount is allocated to the deals pro rata to their allowable amounts (system: in the "
                   "order the claim lists them, each up to its allowable amount)",
    "S3_claim_rounding": "amounts kept unrounded and rounded to the cent at claim level (system: each deal line's "
                         "allowable amount rounded half up to the cent)",
    "S4_strict_codes": "scan rows matched on a 12-digit UPC-A only, shipment rows on a 12-digit UPC-A or 14-digit "
                       "case GTIN only (system: 11-digit UPCs without their check digit and 13-digit EAN codes are "
                       "matched too)",
}
OTHER = {  # natural readings that differ from the documents or the deployed system
    "S3_row_rounding": "each backup row's amount rounded to the cent, then summed",
    "S3_half_even": "deal lines rounded half to even",
    "S5_date_order": "deal caps drawn down in received-date order (system: the order of the claim file)",
    "D1_claim_date": "the date on the retailer's claim taken as its filing date (CTA 4.2: the date Brightwater "
                     "receives the claim)",
    "D2_window_every_claim": "Amendment 1's 90-day filing window applied to every claim (it applies to claims "
                             "received from 2026-08-17)",
    "D3_a2_replaces_a1": "Amendment 2 read as replacing all of Amendment 1, so the filing window stays 120 days (it "
                         "replaces only section 3)",
    "D4_invoice_date": "bill-back and percentage deals earned by invoice date (CTA 3.3-3.4: ship date)",
    "D5_backup_pack": "eaches converted to cases at the pack the retailer's file shows (Notes 3.2: the item "
                      "master's case pack)",
    "D6_latest_price": "percentage deals priced at the latest list price (CTA 3.4: the price in force on the ship "
                       "date)",
    "D7_cap_ignores_settled": "a deal's cap ignores the spend settled before the batch (CTA 3.6)",
    "D8_lump_without_proof": "lump sums allowed without proof of performance (CTA 4.4)",
    "D9_amend_whole_claim": "a deal's amended rate applied to every unit or case of the claim (CTA 2.4: from the "
                            "amendment's effective date)",
    "D10_part_cases": "eaches converted to fractional cases (Notes 3.2: whole cases only)",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
DEAL_SLOTS = 5                     # ClaimLedger 5 reads the first five deal numbers a claim lists
CLAIM_FIELDS = ["approved", "disputed", "reason"]
DEAL_FIELDS = ["allowable", "applied"]
RETAILER_FIELDS = ["claims", "claimed", "approved", "disputed", "written_off"]

_REF = {}


def ref():
    if not _REF:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference.json")) as f:
            _REF.update(json.load(f))
        _REF["_by_upc"] = {it["unit_upc"]: it["item_no"] for it in _REF["items"]}
        _REF["_by_upc11"] = {it["unit_upc"][:11]: it["item_no"] for it in _REF["items"]}
        _REF["_by_gtin"] = {it["case_gtin"]: it["item_no"] for it in _REF["items"]}
        _REF["_pack"] = {it["item_no"]: it["case_pack"] for it in _REF["items"]}
        prices = defaultdict(list)
        for item, eff, price in _REF["prices"]:
            prices[item].append((eff, F(price)))
        _REF["_prices"] = {k: sorted(v) for k, v in prices.items()}
    return _REF


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def iso(s):
    return date.fromisoformat(s.strip()[:10])


def num(s):
    t = re.sub(r"[\s$,]", "", s or "")
    return F(t) if t else F(0)


def load(bdir):
    with open(os.path.join(bdir, "batch.json")) as f:
        meta = json.load(f)
    with open(os.path.join(bdir, "retailer.json")) as f:
        retailer = json.load(f)

    def rows(key):
        out = []
        for path in meta.get(key) or []:
            out += read_csv(os.path.join(bdir, path))
        return out
    return {"meta": meta, "retailer": retailer, "deals": read_csv(os.path.join(bdir, "deals.csv")),
            "deal_items": read_csv(os.path.join(bdir, "deal_items.csv")),
            "amendments": read_csv(os.path.join(bdir, "deal_amendments.csv")),
            "claims": rows("claim_files"), "scan": rows("scan_files"), "ships": rows("shipment_files"),
            "proof": rows("proof_files")}


def rnd(x, places=2, half_even=False):
    """Round a Fraction to `places` decimals, half up (or half to even), symmetric for negatives."""
    if x < 0:
        return -rnd(-x, places, half_even)
    n = x * 10 ** places
    whole, rem = divmod(n.numerator, n.denominator)
    twice = 2 * rem
    if twice > n.denominator or (twice == n.denominator and (not half_even or whole % 2 == 1)):
        whole += 1
    return F(whole, 10 ** places)


def fmt(x, places=2):
    n = rnd(x, places) * 10 ** places
    v = int(n)
    return f"{'-' if v < 0 else ''}{abs(v) // 10 ** places}.{abs(v) % 10 ** places:0{places}d}"


# ---- reading (ClaimLedger 5) -------------------------------------------------------------------------------------
def deal_key(s):
    return re.sub(r"\s+", "", s or "").upper()


def deal_refs(text, f):
    refs = [deal_key(t) for t in re.split(r"[;,]", text or "")]
    refs = [r for r in refs if r]
    if "S1_all_deals" not in f:
        refs = refs[:DEAL_SLOTS]
    out = []
    for r in refs:                        # a deal number listed twice counts once
        if r not in out:
            out.append(r)
    return out


def item_of(code, kind, f):
    """Brightwater item number of a backup row's item code (None if not matched)."""
    r = ref()
    d = re.sub(r"\D", "", code or "")
    if "S4_strict_codes" in f:
        if len(d) == 12:
            return r["_by_upc"].get(d)
        if len(d) == 14 and kind == "ship":
            return r["_by_gtin"].get(d)
        return None
    if len(d) == 14:
        return r["_by_gtin"].get(d)
    if len(d) == 13 and d.startswith("0"):
        d = d[1:]
    if len(d) == 12:
        return r["_by_upc"].get(d)
    if len(d) == 11:
        return r["_by_upc11"].get(d)
    return None


# ---- documents ---------------------------------------------------------------------------------------------------
def window_days(filed, f):
    r = ref()
    if "P1_2024_terms" in f or "D3_a2_replaces_a1" in f:
        return r["window_2024"]
    if "D2_window_every_claim" in f or filed >= iso(r["window_a1_from"]):
        return r["window_a1"]
    return r["window_2024"]


def tolerance(filed, f):
    r = ref()
    if "P1_2024_terms" in f or filed < iso(r["tolerance_from"]):
        return F(r["tolerance_2024"])
    return F(r["tolerance_a2"])


def list_price(item, day, f):
    versions = ref()["_prices"].get(item)
    if not versions:
        raise ValueError(f"no list price for item {item}")
    if "P3_old_prices" in f:
        versions = [v for v in versions if v[0] <= ref()["legacy_price_list"]] or versions[:1]
    if "D6_latest_price" in f:
        return versions[-1][1]
    best = None
    for eff, price in versions:
        if eff <= day.isoformat():
            best = price
    if best is None:
        raise ValueError(f"no list price for item {item} on {day}")
    return best


class Terms:
    """A deal's sheet terms with its amendments: rate by date and the performance period."""

    def __init__(self, row, amendments, f):
        self.type = row["deal_type"].strip().upper()
        if self.type not in ("SCAN", "BILLBACK", "PCT_OFF_LIST", "LUMP_SUM"):
            raise ValueError(f"unknown deal type {row['deal_type']!r}")
        self.base = num(row["rate"])
        self.start, self.end = iso(row["start_date"]), iso(row["end_date"])
        self.rates = []
        whole = None
        for eff, seq, term, value in sorted(amendments):
            if term == "RATE":
                self.rates.append((eff, num(value)))
                whole = num(value)
            elif term == "END_DATE":
                self.end = iso(value)
        if "D9_amend_whole_claim" in f and whole is not None:
            self.base, self.rates = whole, []

    def rate(self, day):
        value = self.base
        for eff, new in self.rates:
            if eff <= day:
                value = new
        return value


def case_qty(row, item, f):
    qty = num(row["qty"])
    if (row.get("uom") or "CS").strip().upper() != "EA":
        return qty
    pack = num(row.get("pack")) if "D5_backup_pack" in f else F(ref()["_pack"][item])
    if pack <= 0:
        return F(0)
    if "D10_part_cases" in f:
        return qty / pack
    return F((qty / pack).numerator // (qty / pack).denominator)


def earned(key, terms, items, claim_rows, f):
    """What a deal earns on one claim's backup (exact, or the sum of rounded rows)."""
    scan, ships, proof = claim_rows
    if terms.type == "LUMP_SUM":
        proved = any(deal_key(p["deal_no"]) == key for p in proof)
        return terms.base if (proved or "D8_lump_without_proof" in f) else F(0)
    total = F(0)
    rows = scan if terms.type == "SCAN" else ships
    for row in rows:
        item = item_of(row["upc"] if terms.type == "SCAN" else row["item_code"], "scan" if terms.type == "SCAN"
                       else "ship", f)
        if item is None or item not in items:
            continue
        if terms.type == "SCAN":
            day = iso(row["scan_date"])
        else:
            day = iso(row["invoice_date"] if "D4_invoice_date" in f else row["ship_date"])
        if not terms.start <= day <= terms.end:
            continue
        if terms.type == "SCAN":
            amount = num(row["units"]) * terms.rate(day)
        elif terms.type == "BILLBACK":
            amount = case_qty(row, item, f) * terms.rate(day)
        else:
            amount = case_qty(row, item, f) * list_price(item, day, f) * terms.rate(day) / 100
        if "S3_row_rounding" in f:
            amount = rnd(amount)
        total += amount
    return total


# ---- settlement ----------------------------------------------------------------------------------------------------
def allocate(claimed, allows, f):
    total = sum(allows, F(0))
    if "S2_pro_rata" not in f:
        out, left = [], claimed
        for a in allows:
            x = min(left, a)
            out.append(x)
            left -= x
        return out
    if claimed >= total or total == 0:
        return list(allows)
    positive = [i for i, a in enumerate(allows) if a > 0]
    out, given = [F(0)] * len(allows), F(0)
    for i in positive[:-1]:
        out[i] = rnd(claimed * allows[i] / total)
        given += out[i]
    out[positive[-1]] = min(allows[positive[-1]], max(F(0), claimed - given))
    return out


def compute(d, flags=()):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    exact, he = "S3_claim_rounding" in f, "S3_half_even" in f
    deals = {}
    for r in d["deals"]:
        k = deal_key(r["deal_no"])
        if k and k not in deals:
            deals[k] = r
    items = defaultdict(set)
    for r in d["deal_items"]:
        items[deal_key(r["deal_no"])].add(r["item_no"].strip().upper())
    amends = defaultdict(list)
    if "P2_no_amendments" not in f:
        for i, r in enumerate(d["amendments"]):
            amends[deal_key(r["deal_no"])].append((iso(r["effective_date"]), i, r["term"].strip().upper(),
                                                   r["new_value"]))
    terms = {k: Terms(r, amends.get(k, []), f) for k, r in deals.items()}
    remaining = {}
    for k, r in deals.items():
        if (r.get("cap") or "").strip() == "":
            remaining[k] = None
        else:
            settled = F(0) if "D7_cap_ignores_settled" in f else num(r.get("settled_to_date"))
            remaining[k] = max(F(0), num(r["cap"]) - settled)
    by_claim = defaultdict(lambda: ([], [], []))
    for i, key in enumerate(("scan", "ships", "proof")):
        for row in d[key]:
            by_claim[row["claim_id"].strip()][i].append(row)
    claims = d["claims"]
    order = list(range(len(claims)))
    if "S5_date_order" in f:
        order.sort(key=lambda i: (iso(claims[i]["received_date"]), i))
    out = [None] * len(claims)
    for i in order:
        c = claims[i]
        cid = c["claim_id"].strip()
        filed = iso(c["claim_date"] if "D1_claim_date" in f else c["received_date"])
        window, tol = window_days(filed, f), tolerance(filed, f)
        claimed = rnd(num(c["claimed_amount"]))
        retailer = (c.get("retailer_id") or d["meta"]["retailer_id"]).strip().upper()
        lines = []
        for key in deal_refs(c.get("deal_refs"), f):
            t = terms.get(key)
            if t is not None and (deals[key].get("retailer_id") or retailer).strip().upper() != retailer:
                t = None                  # another retailer's deal (CTA 2.1)
            if t is None or filed > t.end + timedelta(days=window):
                amount = F(0)
            else:
                amount = earned(key, t, items[key], by_claim[cid], f)
                if not exact:
                    amount = rnd(amount, 2, he)
            if key in remaining and remaining[key] is not None:
                amount = min(amount, remaining[key])
            lines.append([key, amount])
        allows = [a for _, a in lines]
        applied = allocate(claimed, allows, f)
        for (key, _), x in zip(lines, applied):
            if key in remaining and remaining[key] is not None:
                remaining[key] -= x
        total = sum(allows, F(0))
        excess = claimed - sum(applied, F(0))
        if excess <= 0:
            reason, approved, wo = "AP", claimed, F(0)
        elif total > 0 and excess <= tol:
            reason, approved, wo = "WO", claimed, excess
        elif total == 0:
            reason, approved, wo = "NV", F(0), F(0)
        else:
            reason, approved, wo = "OA", sum(applied, F(0)), F(0)
        if exact:
            approved, wo = rnd(approved), rnd(wo)
        out[i] = {"claim_id": cid, "retailer_id": (c.get("retailer_id") or d["meta"]["retailer_id"]).strip(),
                  "claimed": fmt(claimed), "approved": fmt(approved), "disputed": fmt(claimed - approved),
                  "written_off": fmt(wo), "reason": reason,
                  "deals": [{"deal_no": key, "allowable": fmt(a), "applied": fmt(x)}
                            for (key, a), x in zip(lines, applied)]}
    totals = defaultdict(lambda: [0, F(0), F(0), F(0), F(0)])
    for c in out:
        t = totals[c["retailer_id"]]
        t[0] += 1
        for j, k in enumerate(("claimed", "approved", "disputed", "written_off"), 1):
            t[j] += F(c[k])
    retailers = [{"retailer_id": rid, "claims": t[0], "claimed": fmt(t[1]), "approved": fmt(t[2]),
                  "disputed": fmt(t[3]), "written_off": fmt(t[4])} for rid, t in sorted(totals.items())]
    return {"batch_id": d["meta"]["batch_id"], "claims": out, "retailers": retailers}


def cases(result, deal_keys):
    """Test-case values: every claim, the selected (claim, deal) lines and every retailer total."""
    out, lines = {}, {}
    for c in result["claims"]:
        out[f"C:{c['claim_id']}"] = tuple(c[k] for k in CLAIM_FIELDS)
        for ln in c["deals"]:
            lines[(c["claim_id"], ln["deal_no"])] = (ln["allowable"], ln["applied"])
    for cid, deal in deal_keys:
        out[f"A:{cid}|{deal}"] = lines.get((cid, deal), ("0.00", "0.00"))
    for r in result["retailers"]:
        out[f"R:{r['retailer_id']}"] = (str(r["claims"]), r["claimed"], r["approved"], r["disputed"],
                                        r["written_off"])
    return out


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(result, fh, indent=1)
