"""Find the best closing assignment reachable through sequential exchanges."""

from collections import defaultdict
from functools import cache


def program_plan(program, bookings, approvals):
    slots = [row["id"] for row in sorted(program["slots"], key=lambda row: row["start"])]
    position = {identifier: index for index, identifier in enumerate(slots)}
    docket = sorted(bookings, key=lambda row: row["docket"])
    origin = tuple(position[row["current"]] for row in docket)
    allowed = []
    values = []
    for row in docket:
        proof_ids = approvals.get(row["id"], {})
        offers = [(position[option["slot"]], option["value"], proof_ids[option["slot"]])
                  for option in row["alternatives"] if option["slot"] in proof_ids]
        allowed.append([(destination, proof) for destination, _, proof in offers])
        values.append({destination: value for destination, value, _ in offers})

    @cache
    def search(destinations):
        changed = sum(destination >= 0 for destination in destinations)
        current_score = (
            sum(values[index].get(destination, 0) for index, destination in enumerate(destinations)),
            tuple(-destination if destination >= 0 else -len(slots) for destination in destinations),
        )
        best = current_score, ()
        if changed == program["stamps"]:
            return best
        occupied = {destination if destination >= 0 else original for destination, original in zip(destinations, origin)}
        for index, placed in enumerate(destinations):
            if placed >= 0:
                continue
            for destination, proof in allowed[index]:
                if destination in occupied:
                    continue
                moved = destinations[:index] + (destination,) + destinations[index + 1:]
                score, pending = search(moved)
                if score > best[0]:
                    best = score, ((index, destination, proof), *pending)
        return best

    _, actions = search((-1,) * len(docket))
    search.cache_clear()
    for index, destination, proof in actions:
        yield {"booking": docket[index]["id"], "to": slots[destination], "proof": proof}


def plan(shift, approvals):
    by_program = defaultdict(list)
    for row in shift["bookings"]:
        by_program[row["program"]].append(row)
    for program in shift["programs"]:
        yield from program_plan(program, by_program[program["id"]], approvals)
