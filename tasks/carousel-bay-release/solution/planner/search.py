"""Choose releases by backward dynamic programming in each carousel."""

from functools import cache


def plan_carousel(windows, machine, work, routes, blocked):
    index = {window: rank for rank, window in enumerate(windows)}
    bays = {bay: rank for rank, bay in enumerate(machine["bay_capacity"])}
    caps = tuple(machine["bay_capacity"][bay] for bay in bays)
    drains = [
        {bays[bay] for bay in machine["windows"][window]["drain"]}
        for window in windows
    ]
    allowances = [machine["windows"][window]["cycles"] for window in windows]
    limits = [(index[row["first"]], index[row["last"]]) for row in work]
    targets = [bays[row["bay"]] for row in work]
    gate_bays = [
        [[(gate, bays[routes[f"{detent}{gate}"]]) for gate in "AB"
          if f"{detent}{gate}" not in blocked.get(window, ())]
         for detent in range(6)]
        for window in windows
    ]
    end = len(windows)
    all_open = (end,) * len(work)

    def enter(window, detent, closed, occupancy):
        if window == end:
            return 0, all_open, ()
        after_drain = tuple(
            0 if bay in drains[window] else count for bay, count in enumerate(occupancy)
        )
        return search(window, allowances[window], detent, closed, after_drain)

    def key(option):
        return option[0], option[1], len(option[2])

    @cache
    def search(window, cycles_left, detent, closed, occupancy):
        best = enter(window + 1, detent, closed, occupancy)
        if cycles_left == 0:
            return best
        after_turn = (detent + 1) % 6
        left = cycles_left - 1
        points, timing, later = search(window, left, after_turn, closed, occupancy)
        jog = (points, timing, ((window, None, None),) + later)
        best = min(best, jog, key=key)

        for gate, bay in gate_bays[window][detent]:
            if occupancy[bay] >= caps[bay]:
                continue
            filled = occupancy[:bay] + (occupancy[bay] + 1,) + occupancy[bay + 1:]
            for i, (first, last) in enumerate(limits):
                bit = 1 << i
                if closed & bit or targets[i] != bay or not first <= window <= last:
                    continue
                points, timing, later = search(window, left, after_turn, closed | bit, filled)
                delivered = timing[:i] + (window,) + timing[i + 1:]
                option = (points - work[i]["points"], delivered, ((window, i, gate),) + later)
                best = min(best, option, key=key)
        return best

    _, timing, steps = enter(0, machine["start_detent"], 0, (0,) * len(bays))
    search.cache_clear()
    actions = []
    for window, tote, gate in steps:
        row = {"window": windows[window], "carousel": machine["id"], "op": "jog"}
        if tote is not None:
            row.update(op="load", tote=work[tote]["id"], gate=gate)
        actions.append(row)
    return {row["id"]: index for row, index in zip(work, timing)}, actions


def plan(scenario, routes, blocked=None):
    actions = []
    blocked = blocked or {}
    for machine in scenario["carousels"]:
        machine_id = machine["id"]
        work = sorted(
            (row for row in scenario["totes"] if row["carousel"] == machine_id),
            key=lambda row: row["docket"],
        )
        _, steps = plan_carousel(scenario["windows"], machine, work, routes[machine_id],
                                 blocked.get(machine_id, {}))
        actions.extend(steps)
    return actions
