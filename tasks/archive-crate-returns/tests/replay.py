"""Apply a return plan to the desk state."""

import json
from collections import defaultdict


def read_actions(stream):
    for line_number, line in enumerate(stream, start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or any(
            not isinstance(row.get(field), str) for field in ("window", "lane", "op")
        ):
            raise ValueError(f"invalid action at line {line_number}")
        if row["op"] == "file":
            evidence = row.get("evidence")
            if (
                isinstance(row.get("batch"), str) and isinstance(evidence, list)
                and all(isinstance(item, str) for item in evidence)
            ):
                yield row
                continue
        if row["op"] == "stage" and isinstance(row.get("crate"), str):
            yield row
            continue
        raise ValueError(f"invalid operation at line {line_number}")


def replay(scenario, actions, proofs):
    windows = scenario["windows"]
    positions = {window: position for position, window in enumerate(windows)}
    lanes = {lane["id"]: lane for lane in scenario["lanes"]}
    batches = {batch["id"]: batch for batch in scenario["batches"]}
    crates = {crate["id"]: crate for crate in scenario["crates"]}
    stored = {key: dict.fromkeys(lane["racks"], 0) for key, lane in lanes.items()}
    filings = {}
    closing = {key: {"status": "open"} for key in crates}
    grouped = defaultdict(list)
    for action in actions:
        grouped[action["window"]].append(action)

    for position, window in enumerate(windows):
        remaining = {}
        for key, lane in lanes.items():
            booking = lane["windows"][window]
            remaining[key] = booking["slots"]
            for rack in booking["pickup"]:
                stored[key][rack] = 0

        for action in grouped[window]:
            lane = action["lane"]
            if not remaining.get(lane):
                continue
            remaining[lane] -= 1
            if action["op"] == "file":
                batch_id = action["batch"]
                batch = batches.get(batch_id)
                if batch and batch["lane"] == lane and batch_id not in filings:
                    proposed = sorted(action["evidence"])
                    filings[batch_id] = proposed if proposed == proofs.get(batch_id) else None
                continue

            crate_id = action["crate"]
            crate = crates.get(crate_id)
            if crate is None or closing[crate_id]["status"] != "open":
                continue
            batch_id = crate["batch"]
            if batches[batch_id]["lane"] != lane or not filings.get(batch_id):
                continue
            rack = crate["rack"]
            if not positions[crate["ready"]] <= position <= positions[crate["due"]]:
                continue
            if stored[lane][rack] >= lanes[lane]["racks"][rack]:
                continue
            stored[lane][rack] += 1
            closing[crate_id] = {
                "status": "staged",
                "window": window,
                "evidence": filings[batch_id],
            }
    return closing
