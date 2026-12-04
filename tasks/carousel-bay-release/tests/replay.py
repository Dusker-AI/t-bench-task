"""Replay stock-tote actions against the surveyed installation."""

import json
from collections import defaultdict


def read_actions(stream):
    for line_number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or any(
            not isinstance(row.get(field), str) for field in ("window", "carousel", "op")
        ):
            raise ValueError(f"invalid action at line {line_number}")
        if row["op"] == "jog":
            yield row
        elif row["op"] == "load" and isinstance(row.get("tote"), str) and row.get("gate") in ("A", "B"):
            yield row
        else:
            raise ValueError(f"invalid operation at line {line_number}")


def replay(scenario, actions, installation, isolates=None, clearances=None):
    isolates = isolates or {}
    clearances = clearances or {}
    windows = scenario["windows"]
    order = {window: index for index, window in enumerate(windows)}
    carousels = {row["id"]: row for row in scenario["carousels"]}
    totes = {row["id"]: row for row in scenario["totes"]}
    positions = {machine: row["start_detent"] for machine, row in carousels.items()}
    loads = {machine: dict.fromkeys(row["bay_capacity"], 0) for machine, row in carousels.items()}
    closing = {name: {"status": "open"} for name in totes}
    queued = defaultdict(list)
    for action in actions:
        queued[action["window"]].append(action)

    for ordinal, window in enumerate(windows):
        remaining = {}
        for machine, row in carousels.items():
            booking = row["windows"][window]
            remaining[machine] = booking["cycles"]
            for bay in booking["drain"]:
                loads[machine][bay] = 0

        for action in queued[window]:
            machine = action["carousel"]
            if not remaining.get(machine):
                continue
            detent = positions[machine]
            remaining[machine] -= 1
            positions[machine] = (detent + 1) % 6
            if action["op"] == "jog":
                continue
            name = action["tote"]
            tote = totes.get(name)
            stamp = clearances.get(machine, {}).get(window)
            if (
                tote is None or tote["carousel"] != machine or closing[name]["status"] != "open"
                or not order[tote["first"]] <= ordinal <= order[tote["last"]]
                or stamp is not None and action.get("stamp") != stamp
            ):
                continue
            board = installation[machine]
            pin = board["leads"][f"{detent}{action['gate']}"]
            if pin in isolates.get(machine, {}).get(window, ()):
                continue
            bay = board["pins"][pin]
            if loads[machine][bay] >= carousels[machine]["bay_capacity"][bay]:
                continue
            loads[machine][bay] += 1
            if bay == tote["bay"]:
                closing[name] = {"status": "delivered", "window": window}
            else:
                closing[name] = {"status": "misrouted", "window": window, "bay": bay}
    return closing
