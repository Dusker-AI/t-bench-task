"""Northgate's replacement billing engine: NGT-BIL-2026 (the Interconnect Agreement standard terms with Amendments 1
and 2, the customer's schedule, rate deck and rate notifications, the Surcharge Schedule 2026 with its Amendment 1,
the Time Bands and Billing Calendar 2026 and the FX Policy), with TariffLine 6's behaviour wherever those documents
leave a detail open (NGT-BIL-2026 1.2).

TariffLine 6 behaviour kept (established against the deployed system, not its out-of-date guide):
- a dialled number keeps its digits only, then loses one leading international prefix (00 or 011); a national
  trunk 0 written after the country code is kept;
- a dialled number is matched on its first seven digits only: the call goes to the longest deck code of at most
  seven digits that begins the number, so a deck code longer than seven digits is never used;
- a call is rated in the time band in which it starts;
- a call of zero seconds is billed as one first increment;
- each call's charge and surcharge is rounded half up to four decimals, each invoice line to the cent.
"""
import csv
import json
import os
from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal as D, getcontext

getcontext().prec = 60
HERE = os.path.dirname(os.path.abspath(__file__))
FOUR, CENT, SIXTY = D("0.0001"), D("0.01"), D(60)
MATCH_WIDTH = 7

# Interconnect Agreement, standard terms (2024 edition) clause 4.1; Amendment 1 section 2 (by call start date).
BASE_INCREMENTS = {"FIXED": (60, 60), "MOBILE": (30, 6), "PREMIUM": (1, 1), "SATELLITE": (60, 60)}
MOBILE_60_60_FROM = date(2026, 11, 9)
# Clause 4.2; Amendment 2 (which replaced Amendment 1 section 3 before it took effect).
MINIMUM_CHARGE = [(date(2026, 10, 1), D("0.0065")), (date(1900, 1, 1), D("0.0050"))]
NOTICE = timedelta(days=7)                                    # clause 3.4, increases only
# Surcharge Schedule 2026 (NEO, per billed minute) and its Amendment 1.
NEO_RATE = [(date(2026, 11, 16), D("0.0185")), (date(2026, 4, 1), D("0.0120"))]
EEA = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LI LT LU MT NL NO PL PT RO SK SI ES SE".split())
# Time Bands and Billing Calendar 2026.
BILLING_HOLIDAYS = {date.fromisoformat(x) for x in (
    "2026-01-01 2026-01-19 2026-02-16 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-10-12 2026-11-11 "
    "2026-11-26 2026-11-27 2026-12-24 2026-12-25 2026-12-31").split()}


def half_up(x, step):
    return x.quantize(step, rounding=ROUND_HALF_UP)


def dated(schedule, day):
    for start, value in schedule:
        if day >= start:
            return value
    return None


def read_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def answer_time(text):
    t = datetime.fromisoformat(text.strip().replace(" ", "T").replace("Z", "+00:00"))
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def seconds(text):
    value = D(text.strip() or "0").to_integral_value(rounding=ROUND_CEILING)
    return max(int(value), 0)


def dialled_digits(raw):
    number = "".join(ch for ch in raw if ch.isdigit())
    for intl in ("00", "011"):
        if number.startswith(intl):
            return number[len(intl):]
    return number


class FxTable:
    def __init__(self):
        self.by_month = {}
        for row in read_rows(os.path.join(HERE, "fx_rates.csv")):
            key = (row["rate_date"][:7], row["currency"].upper())
            if key not in self.by_month or row["rate_date"] > self.by_month[key][0]:
                self.by_month[key] = (row["rate_date"], D(row["per_usd"]))

    def billing_rate(self, currency, billing_month):
        year, month = (int(x) for x in billing_month.split("-"))
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)     # the month before the billing month
        return self.by_month[(f"{year:04d}-{month:02d}", currency)][1]


class RateBook:
    """The customer's deck codes and, per code and band, the rates in force over time."""

    def __init__(self, deck_rows, notifications):
        self.codes = OrderedDict()
        for row in deck_rows:
            code = "".join(ch for ch in row["prefix"] if ch.isdigit())
            if code and code not in self.codes:
                self.codes[code] = row
        self.history = {}
        for code, row in self.codes.items():
            for band, column in (("PEAK", "rate_peak"), ("OFFPEAK", "rate_offpeak")):
                self.history[(code, band)] = [(date.min, D(row[column]))]
        ordered = sorted(enumerate(notifications), key=lambda item: (item[1]["effective_date"],
                                                                      item[1]["notified_date"], item[0]))
        for _, note in ordered:
            code = "".join(ch for ch in note["prefix"] if ch.isdigit())
            if code not in self.codes:
                continue
            stated = date.fromisoformat(note["effective_date"][:10])
            notified = date.fromisoformat(note["notified_date"][:10])
            for band, column in (("PEAK", "rate_peak"), ("OFFPEAK", "rate_offpeak")):
                new = D(note[column])
                before = self.rate(code, band, stated - timedelta(days=1))
                start = max(stated, notified + NOTICE) if new > before else stated
                self.history[(code, band)].append((start, new))

    def rate(self, code, band, day):
        best = None
        for start, value in self.history[(code, band)]:
            if start <= day and (best is None or start >= best[0]):
                best = (start, value)
        return best[1]

    def match(self, number):
        head = number[:MATCH_WIDTH]
        for width in range(len(head), 0, -1):
            if head[:width] in self.codes:
                return head[:width]
        return None


def time_band(moment):
    if moment.weekday() >= 5 or moment.date() in BILLING_HOLIDAYS:
        return "OFFPEAK"
    return "PEAK" if 8 <= moment.hour < 20 else "OFFPEAK"


def billing_increment(cls, day):
    if cls == "MOBILE" and day >= MOBILE_60_60_FROM:
        return 60, 60
    return BASE_INCREMENTS[cls]


def billed(duration, increment):
    first, step = increment
    duration = max(duration, 1)
    if duration <= first:
        return first
    return first + ((duration - first + step - 1) // step) * step


class Line:
    __slots__ = ("calls", "secs", "amount")

    def __init__(self):
        self.calls, self.secs, self.amount = 0, 0, D(0)

    def add(self, secs, amount):
        self.calls += 1
        self.secs += secs
        self.amount += amount

    def out(self):
        return {"calls": self.calls, "minutes": f"{half_up(D(self.secs) / SIXTY, CENT):.2f}",
                "amount": f"{half_up(self.amount, CENT):.2f}"}


def run(root):
    with open(os.path.join(root, "period.json")) as f:
        period = json.load(f)
    with open(os.path.join(root, "customer.json")) as f:
        customer = json.load(f)
    book = RateBook(read_rows(os.path.join(root, "deck.csv")), read_rows(os.path.join(root, "notifications.csv")))
    currency = customer["invoice_currency"].strip().upper()
    fx = None if currency == "USD" else FxTable().billing_rate(currency, period["billing_month"])

    def local(usd):
        return usd if fx is None else half_up(usd * fx, FOUR)

    calls, lines, extras = [], {}, {}
    for name in period["cdr_files"]:
        for cdr in read_rows(os.path.join(root, name)):
            start = answer_time(cdr["start_time"])
            code = book.match(dialled_digits(cdr["b_number"]))
            if code is None:
                calls.append({"call_id": cdr["call_id"], "prefix": None, "destination": None, "band": None,
                              "billed_seconds": 0, "charge": "0.0000", "surcharge": "0.0000"})
                continue
            entry = book.codes[code]
            cls = entry["class"].strip().upper()
            band = time_band(start)
            rate = local(book.rate(code, band, start.date()))
            secs = billed(seconds(cdr["duration"]), billing_increment(cls, start.date()))
            charge = max(half_up(D(secs) * rate / SIXTY, FOUR), local(dated(MINIMUM_CHARGE, start.date())))
            lines.setdefault((entry["destination"].strip(), band, rate), Line()).add(secs, charge)
            surcharge = D("0.0000")
            origin = cdr.get("origin_country", "").strip().upper()
            neo = dated(NEO_RATE, start.date())
            if neo is not None and cls == "MOBILE" and entry["country"].strip().upper() in EEA and origin not in EEA:
                neo = local(neo)
                surcharge = half_up(D(secs) * neo / SIXTY, FOUR)
                extras.setdefault(("NEO", neo), Line()).add(secs, surcharge)
            calls.append({"call_id": cdr["call_id"], "prefix": code, "destination": entry["destination"].strip(),
                          "band": band, "billed_seconds": secs, "charge": f"{charge:.4f}",
                          "surcharge": f"{surcharge:.4f}"})
    invoice_lines = [{"destination": d, "band": b, "rate": f"{r:.4f}", **line.out()}
                     for (d, b, r), line in sorted(lines.items())]
    surcharge_lines = [{"code": c, "rate": f"{r:.4f}", **line.out()} for (c, r), line in sorted(extras.items())]
    total = sum((D(x["amount"]) for x in invoice_lines + surcharge_lines), D("0.00"))
    return {"period_id": period["period_id"], "customer_id": customer["customer_id"], "invoice_currency": currency,
            "calls": calls, "lines": invoice_lines, "surcharges": surcharge_lines, "total": f"{total:.2f}"}


def write(result, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
