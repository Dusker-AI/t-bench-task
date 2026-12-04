"""Find the best feasible booking given the authoritative aircheck IDs."""

from collections import defaultdict
from functools import lru_cache


def bits(mask):
    while mask:
        lowest = mask & -mask
        yield lowest.bit_length() - 1
        mask ^= lowest


def compatible(left, right, spacing):
    _, start, end, _ = left
    _, other_start, other_end, _ = right
    return end + spacing <= other_start or other_end + spacing <= start


def station_plan(station, spots, proofs):
    breaks = station["breaks"]
    if not breaks:
        return
    positions = {row["id"]: index for index, row in enumerate(breaks)}
    end = breaks[-1]["start"] + breaks[-1]["ticks"]
    capacity = sum(row["ticks"] for row in breaks)
    break_bits = [sum(row["ticks"] for row in breaks[:index]) for index in range(len(breaks))]
    ordered = []
    placements = []
    for spot in sorted(spots, key=lambda row: row["docket"]):
        if spot["incident"] not in proofs:
            continue
        start_break, final_break = positions[spot["ready"]], positions[spot["due"]]
        duration = spot["ticks"]
        options = []
        for index in range(start_break, final_break + 1):
            row = breaks[index]
            for offset in range(row["ticks"] - duration + 1):
                start = row["start"] + offset
                slots = ((1 << duration) - 1) << (break_bits[index] + offset)
                options.append((index, start, start + duration, slots))
        if options:
            ordered.append(spot)
            placements.append(options)
    if not ordered:
        return

    # A placement narrows every other spot's allowed starts. The masks
    # capture both shared airtime and sponsor spacing across breaks.
    limits = []
    for rank, options in enumerate(placements):
        sponsor = ordered[rank]["sponsor"]
        cooldown = [station["spacing"][sponsor] if row["sponsor"] == sponsor else 0 for row in ordered]
        limits.append([
            tuple(sum(1 << k for k, other in enumerate(group) if compatible(choice, other, spacing))
                  for group, spacing in zip(placements, cooldown))
            for choice in options
        ])

    def assign(domains, rank, choice):
        narrowed = []
        for other, (domain, limit) in enumerate(zip(domains, limits[rank][choice])):
            if other == rank or not domain:
                narrowed.append(0)
                continue
            allowed = domain & limit
            if not allowed:
                return None
            narrowed.append(allowed)
        return tuple(narrowed)

    @lru_cache(maxsize=65536)
    def occupied_options(rank, domain):
        slots = 0
        for choice in bits(domain):
            slots |= placements[rank][choice][3]
        return slots

    @lru_cache(maxsize=65536)
    def feasible(domains):
        active = [rank for rank, domain in enumerate(domains) if domain]
        if not active:
            return True
        slots = 0
        duration = 0
        for rank in active:
            slots |= occupied_options(rank, domains[rank])
            duration += ordered[rank]["ticks"]
        if slots.bit_count() < duration:
            return False
        rank = min(active, key=lambda index: (domains[index].bit_count(), -ordered[index]["ticks"]))
        for choice in bits(domains[rank]):
            after = assign(domains, rank, choice)
            if after is not None and feasible(after):
                return True
        return False

    def earliest(domains):
        chosen = {}
        for rank in range(len(domains)):
            for choice in bits(domains[rank]):
                after = assign(domains, rank, choice)
                if after is not None and feasible(after):
                    chosen[rank] = placements[rank][choice]
                    domains = after
                    break
        return chosen

    subsets = []
    for subset in range(1 << len(ordered)):
        selected = [ordered[rank] for rank in bits(subset)]
        if sum(row["ticks"] for row in selected) <= capacity:
            subsets.append((sum(row["points"] for row in selected), subset))
    top_points = -1
    top_starts = (end,) * len(ordered)
    top_placements = {}
    for points, subset in sorted(subsets, reverse=True):
        if points < top_points:
            break
        domains = tuple((1 << len(group)) - 1 if subset & (1 << rank) else 0 for rank, group in enumerate(placements))
        if not feasible(domains):
            continue
        chosen = earliest(domains)
        starts = tuple(chosen[rank][1] if rank in chosen else end for rank in range(len(ordered)))
        if points > top_points or starts < top_starts:
            top_points, top_starts, top_placements = points, starts, chosen

    cursors = [row["start"] for row in breaks]
    for rank, (index, start, finish, _) in sorted(top_placements.items(), key=lambda item: item[1][1]):
        break_id = breaks[index]["id"]
        if start > cursors[index]:
            yield {"break": break_id, "op": "wait", "ticks": start - cursors[index]}
        spot = ordered[rank]
        yield {"break": break_id, "op": "play", "spot": spot["id"], "proof": proofs[spot["incident"]]}
        cursors[index] = finish


def plan(shift, proofs):
    by_station = defaultdict(list)
    for spot in shift["spots"]:
        by_station[spot["station"]].append(spot)
    for station in shift["stations"]:
        yield from station_plan(station, by_station[station["id"]], proofs)
