"""Exact backward search over handling slots and rack space."""

from functools import cache


def lane_plan(scenario, lane, proofs, batches, crates):
    windows = scenario["windows"]
    count = len(windows)
    positions = {window: index for index, window in enumerate(windows)}
    racks = tuple(lane["racks"])
    capacities = tuple(lane["racks"].values())
    bookings = [lane["windows"][window] for window in windows]
    pickup = [{racks.index(rack) for rack in booking["pickup"]} for booking in bookings]
    batch_bits = {batch["id"]: 1 << index for index, batch in enumerate(batches)}
    usable = tuple((batch["id"], batch_bits[batch["id"]]) for batch in batches if batch["id"] in proofs)
    crate_data = [
        (1 << index, batch_bits[crate["batch"]], racks.index(crate["rack"]), crate["points"],
         positions[crate["ready"]], positions[crate["due"]], (count + 1) ** (len(crates) - 1 - index))
        for index, crate in enumerate(crates)
    ]

    @cache
    def best(window, slots, filed, staged, stock):
        if window == count:
            return (0, 0), None, None

        following = window + 1
        if following == count:
            advance = (following, 0, filed, staged, stock)
        else:
            after_pickup = tuple(0 if index in pickup[following] else used for index, used in enumerate(stock))
            advance = (following, bookings[following]["slots"], filed, staged, after_pickup)
        score = best(*advance)[0]
        choice, successor = None, advance

        if slots == 0:
            return score, choice, successor

        def consider(step, action, points=0, priority=0):
            nonlocal score, choice, successor
            future_points, future_priority = best(*step)[0]
            value = points + future_points, priority + future_priority
            if value > score:
                score, choice, successor = value, action, step

        for batch, bit in usable:
            if not filed & bit:
                step = (window, slots - 1, filed | bit, staged, stock)
                consider(step, {"op": "file", "batch": batch, "evidence": proofs[batch]})

        for crate, data in zip(crates, crate_data):
            bit, batch, rack, points, ready, due, weight = data
            if (
                not staged & bit and filed & batch and ready <= window <= due
                and stock[rack] < capacities[rack]
            ):
                updated = stock[:rack] + (stock[rack] + 1,) + stock[rack + 1:]
                step = (window, slots - 1, filed, staged | bit, updated)
                consider(step, {"op": "stage", "crate": crate["id"]}, points, (count - window) * weight)
        return score, choice, successor

    state = (0, bookings[0]["slots"], 0, 0, (0,) * len(racks))
    actions = []
    while state[0] < count:
        _, action, next_state = best(*state)
        if action:
            actions.append({"window": windows[state[0]], "lane": lane["id"], **action})
        state = next_state
    return actions


def plan(scenario, proofs):
    actions = []
    for lane in scenario["lanes"]:
        batches = [batch for batch in scenario["batches"] if batch["lane"] == lane["id"]]
        batch_ids = {batch["id"] for batch in batches}
        crates = sorted(
            (crate for crate in scenario["crates"] if crate["batch"] in batch_ids),
            key=lambda crate: crate["docket"],
        )
        actions.extend(lane_plan(scenario, lane, proofs, batches, crates))
    return actions
