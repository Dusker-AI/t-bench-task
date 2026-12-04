"""Resolve which alternatives the booking holder has authorized."""

import re


def approved_destinations(note, choices):
    by_label = {row["label"]: row for row in choices}
    accepted = set()
    statements = re.split(r"(?<=[.!?])\s+", note)
    if re.search(r'\bapprove\b[^.!?]*\bany listed alternative\b', note, re.IGNORECASE):
        accepted.update(row["id"] for row in choices)
    for statement in statements:
        cue = statement.lower()
        if not re.search(r"\bi approve\b", cue) or "soundcheck" in cue:
            continue
        mentioned = [by_label[label] for label in re.findall(r'"([^"]+)"', statement) if label in by_label]
        if len(mentioned) > 1 and re.search(r"\bstarts (earlier|later)\b", cue):
            choose = max if "starts later" in cue else min
            mentioned = [choose(mentioned, key=lambda row: row["start"])]
        minimum = re.search(r"at least (\d+) minutes", cue)
        if minimum:
            mentioned = [row for row in mentioned if row["minutes"] >= int(minimum[1])]
        if re.search(r"\bif\b[^.]*\b(?:has|with) a piano\b|\bsubject to a piano\b", cue):
            mentioned = [row for row in mentioned if row["piano"]]
        accepted.update(row["id"] for row in mentioned)
    return accepted


def authorized_moves(shift, reports):
    signed = {}
    for report in reports:
        if report["status"] != "signed":
            continue
        booking = report["booking"]
        if booking not in signed or signed[booking]["revision"] < report["revision"]:
            signed[booking] = report
    slots = {row["id"]: row for program in shift["programs"] for row in program["slots"]}
    result = {}
    for row in shift["bookings"]:
        report = signed.get(row["id"])
        if report is None:
            continue
        choices = [slots[offer["slot"]] for offer in row["alternatives"]]
        accepted = approved_destinations(report["note"], choices)
        if accepted:
            result[row["id"]] = dict.fromkeys(accepted, report["id"])
    return result
