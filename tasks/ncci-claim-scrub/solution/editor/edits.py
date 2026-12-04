"""PTP, MUE and add-on edits (CEP-4.2 sections 5-7, bulletins B-2026-10A and B-2026-10B)."""
from collections import defaultdict
from datetime import date, datetime, timezone

from .claims import receipt_time

PTP_MODIFIERS = {"59", "XE", "XP", "XS", "XU"}                 # CEP 5.4
X_MODIFIER_CUTOVER = datetime(2026, 10, 20, tzinfo=timezone.utc)  # B-2026-10B 1.1 (replaces B-2026-10A 2.1)


def is_em(code):
    return code.isdigit() and 99202 <= int(code) <= 99499


def ptp_row_applies(row, dos):
    """5.2: effective_date <= DOS, and DOS < deletion_date when there is one."""
    if date.fromisoformat(row["effective_date"]) > dos:
        return False
    return not row["deletion_date"] or dos < date.fromisoformat(row["deletion_date"])


def bypass_modifiers(line, x_codes):
    allowed = set(PTP_MODIFIERS)
    if is_em(line.code):
        allowed.add("25")                                   # 25 only on E/M column-2 lines (5.4)
    if line.code in x_codes and receipt_time(line.claim) >= X_MODIFIER_CUTOVER:
        allowed.discard("59")                               # B-2026-10B: use XE/XP/XS/XU instead
    return allowed


def apply_ptp(lines, encounters, ptp_rows, supported, x_codes, denied):
    by_column_2 = defaultdict(list)
    for row in ptp_rows:
        by_column_2[row["column_2"]].append(row)
    for line in lines:
        if line.source != "B":
            continue
        for row in by_column_2.get(line.code, []):
            indicator = row["modifier_indicator"]
            if indicator == "9" or not ptp_row_applies(row, line.dos):
                continue
            # 5.6: any context line with the column-1 code is a partner, whatever its own decision
            if not any(p is not line and p.code == row["column_1"] for p in encounters[line.encounter]):
                continue
            if indicator == "1" and any((line.claim_id, line.line_no, m) in supported
                                        for m in line.modifiers if m in bypass_modifiers(line, x_codes)):
                continue
            denied[id(line)] = "PTP"
            break


def _mue_row(mue_rows, code, dos):
    for row in mue_rows:
        if row["hcpcs"] == code and date.fromisoformat(row["effective_date"]) <= dos <= date.fromisoformat(row["end_date"]):
            return row
    return None


def _mue_units(line):
    return line.units * (2 if "50" in line.modifiers else 1)    # 6.2: bilateral counts double


def apply_mue(lines, mue_rows, denied):
    per_day = defaultdict(list)
    for line in lines:
        row = _mue_row(mue_rows, line.code, line.dos)
        if row is None:
            continue
        value = int(row["mue_value"])
        if row["mai"] == "1":
            if line.source == "B" and id(line) not in denied and _mue_units(line) > value:
                denied[id(line)] = "MUE"
        else:
            per_day[(line.encounter, line.code)].append((line, value))
    for items in per_day.values():
        value = items[0][1]
        total = sum(_mue_units(l) for l, _ in items if not (l.source == "B" and denied.get(id(l)) == "PTP"))
        if total > value:
            for l, _ in items:
                if l.source == "B" and id(l) not in denied:
                    denied[id(l)] = "MUE"


def apply_addon(lines, encounters, addon, denied):
    primaries_ok = dict(denied)    # 7.2: primaries are judged on their PTP/MUE outcome only
    for line in lines:
        if line.source != "B" or id(line) in denied or line.code not in addon:
            continue
        if not any(p is not line and p.code in addon[line.code] and not (p.source == "B" and id(p) in primaries_ok)
                   for p in encounters[line.encounter]):
            denied[id(line)] = "ADDON"
