# Exchange desk handbook

## D1. Scenario

The UTF-8 packet contains `shift.json` and `acceptances.jsonl`. Identifiers and labels are case-sensitive.

| Shift field | Contents |
|---|---|
| `programs` | Each program has string `id`, an integer `stamps` request budget and its `slots`. A slot has string `id`, display `label`, `start` in minutes from midnight, positive `minutes` duration and Boolean `piano`. Slot IDs are globally unique. Labels and start minutes are unique within each program. |
| `bookings` | Each booking has string `id`, `program`, `current` slot ID and an `intake` suggested slot ID or null. It has a unique integer `docket` rank within its program and `alternatives`, each with a `slot` ID and positive integer `value` for exchanging into it. |

A packet has at most three programs. A program has at most ten slots, eight bookings and five stamps. Each booking has up to three different alternatives in its program, each different from its current slot. Each current slot starts with exactly one booking. Timetable and alternative list order have no authority over start time or approval.

## D2. Action file

Write one JSON object per line. Every move names string values for the booking, the alternative slot, and the proof ID.

```jsonl
{"booking":"B-35","to":"S-22","proof":"R-78"}
```

File order is the order of requests. Blank lines, JSON formatting, property order and extra fields have no effect. An empty plan is valid. A malformed action fails the scenario.

## D3. Silent replay

Programs keep separate occupancy and stamp budgets. A request for an unknown booking has no effect. If its program has no stamps left the request has no effect.

Every other request spends one stamp. The first request for a booking locks it for the day, even if the request fails. A later request for that booking spends a stamp and cannot move it.

A first request moves the booking when the destination is a listed alternative, has no current occupant, and the cited controlling report approves that destination for the rehearsal. A successful move occupies the destination and releases the original slot immediately. A failed move leaves the booking in place. There is no move result available to the planner while submitting its plan.

## D4. Objective

For each program, maximize the sum of the values of completed exchanges. An unmoved booking contributes zero. Among plans with the same total, consider the bookings in ascending docket order. Compare the start minute of each booking's destination, with a stay sorting after every move. Prefer the earlier start at the first difference.

The verifier checks each booking's final slot and, if moved, its proof ID. All action sequences that yield the same final booking records are accepted.
