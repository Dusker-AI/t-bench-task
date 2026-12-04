"""Apply the documented traffic desk semantics to a submitted action file."""

import json
from collections import defaultdict


def read_actions(stream):
    for number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        action = json.loads(line)
        if not isinstance(action, dict) or not isinstance(action.get("break"), str):
            raise ValueError(f"invalid action at line {number}")
        if action.get("op") == "wait":
            ticks = action.get("ticks")
            valid = type(ticks) is int and ticks > 0
        elif action.get("op") == "play":
            valid = all(isinstance(action.get(field), str) for field in ("spot", "proof"))
        else:
            valid = False
        if not valid:
            raise ValueError(f"invalid action at line {number}")
        yield action


def replay(shift, actions, proofs, *, reset_spacing=False):
    by_break = defaultdict(list)
    for action in actions:
        by_break[action["break"]].append(action)
    spots = {row["id"]: row for row in shift["spots"]}
    records = {identifier: {"status": "open"} for identifier in spots}
    for station in shift["stations"]:
        positions = {row["id"]: index for index, row in enumerate(station["breaks"])}
        locked = set()
        next_start = {}
        for index, traffic_break in enumerate(station["breaks"]):
            if reset_spacing:
                next_start.clear()
            break_id = traffic_break["id"]
            cursor = traffic_break["start"]
            end = cursor + traffic_break["ticks"]
            for action in by_break.get(break_id, ()):
                if cursor == end:
                    break
                start = cursor
                if action["op"] == "wait":
                    cursor = min(end, cursor + action["ticks"])
                    continue
                identifier = action["spot"]
                spot = spots.get(identifier)
                duration = spot["ticks"] if spot else 1
                cursor = min(end, start + duration)
                if spot is None or spot["station"] != station["id"] or identifier in locked:
                    continue
                locked.add(identifier)
                proof = proofs.get(spot["incident"])
                sponsor = spot["sponsor"]
                if (
                    proof is None or action["proof"] != proof
                    or not positions[spot["ready"]] <= index <= positions[spot["due"]]
                    or start + duration > end or start < next_start.get(sponsor, start)
                ):
                    continue
                records[identifier] = {"status": "aired", "break": break_id, "start": start, "proof": proof}
                next_start[sponsor] = start + duration + station["spacing"][sponsor]
    return records
