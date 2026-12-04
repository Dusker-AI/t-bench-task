# Return desk handbook

## D1. Scenario files

Each scenario contains `shift.json`, `packing.jsonl`, and `receiving.jsonl`. All are UTF-8. IDs are case-sensitive. The ledgers follow the [custody guide](custody-evidence.md).

| Shift field | Meaning |
|---|---|
| `windows` | Ordered array of shift window IDs. |
| `lanes` | Records with string `id`, integer capacity per outgoing rack in the `racks` object, and a `windows` object keyed by window ID. |
| `batches` | Records with string `id`, assigned `lane`, ordered `attempts`, and the scheduling export's `preview_attempt`. |
| `crates` | Records with string `id`, its `batch`, assigned `rack`, inclusive `ready` and `due` window IDs, positive integer `points`, and integer `docket` rank unique on that lane. |

A lane's booking for a window contains a nonnegative integer `slots` and a list `pickup` of racks whose previous contents are collected before the window starts. Rack capacities are independent by lane. There are one to four windows, up to three lanes, at most two batches and ten crates per lane, and up to five slots per lane per window.

## D2. Action file

Write a JSON object per line.

```jsonl
{"window":"W-14","lane":"L-22","op":"file","batch":"B-72","evidence":["F-417","R-216"]}
{"window":"W-14","lane":"L-22","op":"stage","crate":"C-37"}
```

All shown scalar fields are strings. `evidence` is an array of record ID strings. Its order is immaterial. Blank lines, JSON formatting, property order and extra properties have no effect. A plan may be empty. A malformed action fails that scenario.

## D3. Replay

The desk gives no response to an action. It groups the file by window ID, processes windows in the order set by the shift, and keeps file order within each window. Actions naming a window or lane absent from the shift have no effect.

Each lane starts with empty racks and unfiled batches. At the start of a window, collect the contents of its listed pickup racks and refresh its handling slots. Collecting a rack frees space and preserves each crate's recorded staging. Other racks retain their contents.

Every action for a known lane and window with space in the handling budget spends one slot. When the lane is out of slots, further actions in that window have no effect.

- `file` names a batch on that lane. Its first filing permanently records an approval when the evidence array contains exactly the controlling pair of distinct IDs. Any other evidence voids the batch. A later filing of the same batch has no effect. Filing an unknown batch or one on another lane cannot change a batch.
- `stage` places an open crate in its assigned rack. The crate must belong to a batch approved on this lane, be within its ready and due windows, and have room in its rack. When staging succeeds, the crate closes permanently, occupies one rack position, and records the window and the approved evidence pair. All other staging attempts spend their slot and leave the crate unchanged.

## D4. Release target

Within each lane, maximize the total points of staged crates. Among plans with the same points, prefer the earliest staging in docket order. Compare the list of staging window positions in ascending docket rank and prefer the smaller position at the first difference. An open crate sorts after every window.

For each staged crate, the verifier checks its status, staging window and evidence pair. An open crate has only open status. Any plan yielding the same closing records is accepted.
