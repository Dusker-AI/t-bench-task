"""Replay exchange requests and return the final state of each booking."""

import json


def read_actions(stream):
    for number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) for key in ("booking", "to", "proof")):
            raise ValueError(f"invalid move at line {number}")
        yield row


def replay(shift, actions, approvals):
    bookings = {row["id"]: row for row in shift["bookings"]}
    free_stamps = {row["id"]: row["stamps"] for row in shift["programs"]}
    occupied = {row["current"] for row in bookings.values()}
    locked = set()
    records = {key: {"slot": row["current"]} for key, row in bookings.items()}
    for action in actions:
        key = action["booking"]
        if key not in bookings:
            continue
        row = bookings[key]
        program = row["program"]
        if free_stamps[program] == 0:
            continue
        free_stamps[program] -= 1
        if key in locked:
            continue
        locked.add(key)
        dest = action["to"]
        proof = approvals.get(key, {}).get(dest)
        if proof is None or proof != action["proof"] or dest in occupied:
            continue
        if all(option["slot"] != dest for option in row["alternatives"]):
            continue
        occupied.remove(row["current"])
        occupied.add(dest)
        records[key] = {"slot": dest, "proof": proof}
    return records
