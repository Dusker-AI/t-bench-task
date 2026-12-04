"""Reference model for pbm-claims-cutover: LHP-RX-2026 documents + RxAdjudicate 4 behaviour.

compute(d, flags) returns one result row per claim, in claim-file order:
    (claim_id, ingredient_cost, dispensing_fee, deductible, copay, plan_paid, reject_code), amounts as "0.00" strings.
- no flags                -> the correct replacement (must equal solution/rxaudit);
- LEGACY flags            -> RxAdjudicate 4 as deployed (formulary before Amendment 2, Amendment 1 copays, MAC list
                             LHP-MAC-2026-07); served as the black box;
- single GUIDE/OTHER flag -> a mistake a replacement makes when it trusts the out-of-date RxAdjudicate guide or a
                             natural reading instead of the deployed system or the documents (the mutation matrix).
All arithmetic is exact (Fraction). The plan's formulary is read from plan_tables.json next to this file.
"""
import csv
import json
import os
from collections import defaultdict
from datetime import date
from fractions import Fraction as F

LEGACY = {  # RxAdjudicate 4's LARKSPUR-2026 profile was never updated for Amendments 2 and 3 or the October MAC list
    "P1_pre_a2_formulary": "formulary tiers before Amendment 2 for every fill (Amendment 2 re-tiers seven drugs "
                           "for fills from 2026-11-01)",
    "P2_a1_copays": "tier 1/2 copays of Amendment 1 section 2 ($8/$45); Amendment 3 replaced that section "
                    "($5/$42 from 2026-08-01)",
    "P3_old_mac": "MAC list LHP-MAC-2026-07 for every fill (LHP-MAC-2026-10 applies to fills from 2026-10-26)",
}
GUIDE = {  # what the RxAdjudicate 4 guide says the system does (it doesn't)
    "S1_all_ingredients": "every compound ingredient record is priced (system: only the first five)",
    "S2_fill_date_order": "claims update the accumulators in fill-date order (system: claim-file order)",
    "S3_half_even": "amounts rounded half to even (system: half up)",
    "S4_calendar_month": "quantity limits counted per calendar month (system: paid fills from 30 days before the "
                         "fill date through the fill date)",
    "S5_uc_zero_priced": "a submitted U&C of 0.00 takes part in the lesser-of (system: 0.00 means not submitted)",
    "S6_uc_keeps_fee": "when U&C is lowest the fee is still paid and the ingredient cost is U&C less the fee "
                       "(system: ingredient cost = U&C, dispensing fee 0.00)",
}
OTHER = {  # natural readings that differ from the documents or the deployed system
    "S4_window_29": "quantity-limit window of the fill date and the 29 days before it",
    "D1_a2_all_dates": "Amendment 2 tiers applied to fills before 2026-11-01 too",
    "D2_a3_replaces_all": "Amendment 3 read as replacing all of Amendment 1, so the tier 4/5 coinsurance maximums "
                          "revert to $150/$250 (Amendment 1 section 3 is still in force: $175/$300)",
    "D3_deductible_all_tiers": "deductible applied to tiers 1 and 2 too (plan design: tiers 3-5 only)",
    "D4_latest_mac": "latest MAC list for every fill, whatever the fill date",
    "D5_daw_penalty_in_oop": "DAW penalty counted toward, and capped by, the out-of-pocket maximum",
    "D6_mail_multiplier_at_retail": "retail fills of 61-90 days charged two cost shares (the mail rule), not three",
    "D7_minmax_not_multiplied": "coinsurance minimum and maximum not multiplied for fills over 34 days",
}
ALL_FLAGS = {**LEGACY, **GUIDE, **OTHER}
COLUMNS = ["claim_id", "ingredient_cost", "dispensing_fee", "deductible", "copay", "plan_paid", "reject_code"]

# ---- Plan Design Summary 2026 and amendments -----------------------------------------------------------------
DEDUCTIBLE, OOP_MAX = F(300), F(2800)
COPAY = {"A1": {1: F(8), 2: F(45)}, "A3": {1: F(5), 2: F(42)}}              # Amendment 3 replaced A1 section 2
COINSURANCE = {3: (F("0.30"), F(40), F(90)), 4: (F("0.40"), F(60), F(150)), 5: (F("0.25"), F(100), F(250))}
A1_MAXIMUM = {4: F(175), 5: F(300)}                                         # Amendment 1 section 3, still in force
A2_FROM = date(2026, 11, 1)
COMPOUND_TIER = 3
# ---- Network Pricing Schedule 2026 and Compound Policy -------------------------------------------------------
BRAND_DISC = {"RETAIL": F("0.17"), "MAIL": F("0.22"), "SPECIALTY": F("0.16")}
GENERIC_DISC = {"RETAIL": F("0.78"), "MAIL": F("0.82"), "SPECIALTY": F("0.75")}
FEE = {("RETAIL", "B"): F("1.25"), ("RETAIL", "G"): F("1.75"), ("MAIL", "B"): F(0), ("MAIL", "G"): F(0),
       ("SPECIALTY", "B"): F("7.50"), ("SPECIALTY", "G"): F("7.50")}
COMPOUND_FEE = F(12)
ST_LOOKBACK_DAYS = 180
# ---- RxAdjudicate 4 ------------------------------------------------------------------------------------------
INGREDIENT_SLOTS = 5                    # only the first five ingredient records of a compound are read
QL_LOOKBACK_DAYS = 30                   # paid fills from fill_date - 30 through fill_date count
LEGACY_MAC = "LHP-MAC-2026-07"

_PLAN = {}


def plan():
    if not _PLAN:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan_tables.json")) as f:
            t = json.load(f)
        _PLAN["formulary"] = {(r["gpi"], r["brand_generic"]): r for r in t["formulary"]}
        _PLAN["a2"] = {(r["gpi"], r["brand_generic"]): r["new_tier"] for r in t["amendment2"]}
    return _PLAN


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def load(batch_dir):
    with open(os.path.join(batch_dir, "batch.json")) as f:
        batch = json.load(f)
    compounds = defaultdict(list)
    for r in read_csv(os.path.join(batch_dir, "compounds.csv")):
        compounds[r["claim_id"]].append((r["ndc"], F(r["quantity"])))
    acc = {r["member_id"]: (F(r["deductible_met"] or 0), F(r["oop_met"] or 0))
           for r in read_csv(os.path.join(batch_dir, "accumulators.csv"))}
    prices = {r["ndc"]: (r["gpi"], r["brand_generic"].upper(), F(r["awp_unit_price"]))
              for r in read_csv(os.path.join(batch_dir, "tables", "price_file.csv"))}
    macs, mac_from = defaultdict(dict), {}
    for r in read_csv(os.path.join(batch_dir, "tables", "mac_list.csv")):
        macs[r["mac_list"]][r["gpi"]] = F(r["mac_unit_price"])
        mac_from[r["mac_list"]] = date.fromisoformat(r["effective_date"])
    return {"batch": batch, "claims": read_csv(os.path.join(batch_dir, "claims.csv")), "compounds": compounds,
            "acc": acc, "history": read_csv(os.path.join(batch_dir, "history.csv")), "prices": prices,
            "macs": macs, "mac_from": mac_from}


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
    assert cents == x * 100 and cents >= 0, x
    return f"{cents // 100}.{cents % 100:02d}"


def tier_of(gpi, bg, fill, f):
    row = plan()["formulary"].get((gpi, bg))
    if row is None:
        return None
    new = plan()["a2"].get((gpi, bg))
    if new is not None and "P1_pre_a2_formulary" not in f and (fill >= A2_FROM or "D1_a2_all_dates" in f):
        return new
    return row["tier"]


def mac_unit(d, gpi, fill, f):
    if "P3_old_mac" in f:
        name = LEGACY_MAC
    else:
        live = sorted((eff, name) for name, eff in d["mac_from"].items() if eff <= fill or "D4_latest_mac" in f)
        if not live:
            return None
        name = live[-1][1]
    return d["macs"].get(name, {}).get(gpi)


def ingredient_cost(d, ndc, qty, channel, fill, f):
    he = "S3_half_even" in f
    gpi, bg, awp = d["prices"][ndc]
    disc = BRAND_DISC[channel] if bg == "B" else GENERIC_DISC[channel]
    cost = money(awp * qty * (1 - disc), he)
    if bg == "G":
        mac = mac_unit(d, gpi, fill, f)
        if mac is not None:
            cost = min(cost, money(mac * qty, he))
    return cost


def multiplier(channel, days, f):
    if days <= 34:
        return 1
    if channel == "MAIL" or days <= 60 or "D6_mail_multiplier_at_retail" in f:
        return 2
    return 3


def in_ql_window(prev, fill, f):
    if prev > fill:
        return False
    if "S4_calendar_month" in f:
        return (prev.year, prev.month) == (fill.year, fill.month)
    return (fill - prev).days <= (29 if "S4_window_29" in f else QL_LOOKBACK_DAYS)


def compute(d, flags=(), trace=None):
    f = set(flags)
    assert not f - set(ALL_FLAGS), f - set(ALL_FLAGS)
    he = "S3_half_even" in f
    channel = d["batch"]["channel"].upper()
    claims = d["claims"]
    order = list(range(len(claims)))
    if "S2_fill_date_order" in f:
        order.sort(key=lambda i: date.fromisoformat(claims[i]["fill_date"]))
    acc = {m: [ded, oop] for m, (ded, oop) in d["acc"].items()}
    fills = defaultdict(list)                       # member -> [(gpi, fill date, quantity)] of paid fills
    for h in d["history"]:
        p = d["prices"].get(h["ndc"])
        if p:
            fills[h["member_id"]].append((p[0], date.fromisoformat(h["fill_date"]), F(h["quantity"])))
    out = {}
    for i in order:
        c = claims[i]
        cid, member = c["claim_id"], c["member_id"]
        fill, qty, days = date.fromisoformat(c["fill_date"]), F(c["quantity"]), int(c["days_supply"])
        note = {}

        def reject(code):
            out[cid] = (cid, "0.00", "0.00", "0.00", "0.00", "0.00", code)

        uc = F(c["usual_customary"]) if c["usual_customary"] else None
        if uc is not None and uc == 0 and "S5_uc_zero_priced" not in f:
            uc = None
        gpi, daw2 = None, None
        if c["compound_code"] == "2":
            ings = d["compounds"].get(cid, [])
            if "S1_all_ingredients" not in f:
                ings = ings[:INGREDIENT_SLOTS]
            if any(ndc not in d["prices"] for ndc, _ in ings):
                reject("70")
                continue
            ing = sum((ingredient_cost(d, ndc, q, channel, fill, f) for ndc, q in ings), F(0))
            fee = FEE[(channel, "G")] + COMPOUND_FEE
            tier = COMPOUND_TIER
        else:
            if c["ndc"] not in d["prices"]:
                reject("70")
                continue
            gpi, bg, _ = d["prices"][c["ndc"]]
            tier = tier_of(gpi, bg, fill, f)
            if tier is None:
                reject("70")
                continue
            row = plan()["formulary"][(gpi, bg)]
            if row["prior_auth"] == "Y" and not c["prior_auth"]:
                reject("75")
                continue
            prereq = set(filter(None, row["step_prerequisites"].split(";")))
            if prereq and not any(g in prereq and 0 <= (fill - fd).days <= ST_LOOKBACK_DAYS
                                  for g, fd, _ in fills[member]):
                reject("608")
                continue
            if row["ql_quantity"]:
                used = sum(q for g, fd, q in fills[member] if g == gpi and in_ql_window(fd, fill, f))
                if used + qty > F(row["ql_quantity"]):
                    reject("76")
                    continue
            ing = ingredient_cost(d, c["ndc"], qty, channel, fill, f)
            fee = FEE[(channel, bg)]
            if bg == "B" and (c["daw_code"] or "0") == "2":
                generic_tier, mac = tier_of(gpi, "G", fill, f), mac_unit(d, gpi, fill, f)
                if generic_tier is not None and mac is not None:
                    daw2 = (generic_tier, money(mac * qty, he))
        # ---- lesser of U&C and ingredient cost + dispensing fee ----------------------------------------------
        if uc is not None and uc < ing + fee:
            note["uc"] = True
            if "S6_uc_keeps_fee" in f:
                fee = min(fee, uc)
                ing = uc - fee
            else:
                ing, fee = uc, F(0)
        allowed = ing + fee
        penalty, share_tier, share_allowed = F(0), tier, allowed
        if daw2:
            share_tier = daw2[0]
            penalty = max(F(0), ing - daw2[1])
            share_allowed = allowed - penalty
        # ---- member cost share ---------------------------------------------------------------------------------
        m = multiplier(channel, days, f)
        state = acc.setdefault(member, [F(0), F(0)])
        ded_left, oop_left = max(F(0), DEDUCTIBLE - state[0]), max(F(0), OOP_MAX - state[1])
        ded = min(ded_left, share_allowed) if share_tier >= 3 or "D3_deductible_all_tiers" in f else F(0)
        rest = share_allowed - ded
        if share_tier <= 2:
            share = min(COPAY["A1" if "P2_a1_copays" in f else "A3"][share_tier] * m, rest)
        else:
            rate, low, high = COINSURANCE[share_tier]
            if share_tier in A1_MAXIMUM and "D2_a3_replaces_all" not in f:
                high = A1_MAXIMUM[share_tier]
            k = 1 if "D7_minmax_not_multiplied" in f else m
            share = min(max(low * k, min(money(rate * rest, he), high * k)), rest)
        note["ded_cross"] = F(0) < ded < share_allowed
        note["oop_cap"] = ded + share > oop_left
        ded = min(ded, oop_left)
        share = min(share, oop_left - ded)
        if "D5_daw_penalty_in_oop" in f:
            penalty = min(penalty, oop_left - ded - share)
            state[1] += penalty
        state[0] += ded
        state[1] += ded + share
        copay = share + penalty
        out[cid] = (cid, fmt(ing), fmt(fee), fmt(ded), fmt(copay), fmt(allowed - ded - copay), "")
        if gpi:
            fills[member].append((gpi, fill, qty))
        if trace is not None:
            note.update(tier=share_tier, multiplier=m, penalty=penalty, daw2=bool(daw2))
            trace[cid] = note
    return [out[c["claim_id"]] for c in claims]


def write(rows, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        w.writerows(rows)
