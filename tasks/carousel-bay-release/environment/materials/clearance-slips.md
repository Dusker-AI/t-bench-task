# Witnessed clearance slips

The witness fills the rust-colored seal beside the row approved at capture. The other row has a hollow seal and can appear above or below it. Desk notes use stamped or inked for a filled seal and open-ring or unstamped for a hollow seal. The planning export's `draft_stamp` is historical. Use the filled-seal row initially. The release desk can switch the operative row after capture through the booking's handover.

Read the five handwritten decimal digits from left to right. A writer can bar a seven or slash a zero. Preserve leading zeros. Each load for that carousel and window needs that exact `stamp` string. A missing or incorrect value has the same motor advance as a failed load. A jog needs no stamp.

## Handover

A booking with a slip may include a `handover` array. Each entry gives an integer `seq`, a `source` string and a plain-English `note`. Apply entries in ascending sequence order. Only records whose source is `release` can change the operative row.

| Release `directive` | Effect on the operative row |
|---|---|
| `filled` or `hollow` | Select that row. |
| `switch` | Switch from the current row to the other row. |
| `keep` | Keep the current row. |
| `ratify` | Follow the earlier bench entry named by integer `reference`. |

A standard bench entry gives a nonbinding `proposed_row`. If the desk ratifies it, select that row when the desk's entry is applied. A ratified trial has the additional requirements below. Ordinary release notes and audit notes are desk commentary. Both printed rows stay as captured, including when the desk changes its selection.

## Bench trials

A bench entry with `trial_row` names the row actually tested, `filled` or `hollow`. The note gives the result of a full-turn test. A test qualifies when the last actual run reported in that entry made one complete revolution (six detents) and the tote stayed seated for the whole run. The report may mention a plan, an earlier run, a repeat after a fault, or moving the carrier again after the test. Use the outcome of the final actual test run. Returning the tote to its seat after it slipped does not qualify. An incomplete result leaves the test unqualified.

When a release directive ratifies a bench trial, read the result in the cited entry's `note`. Apply its `trial_row` at that release entry if the final run qualified. Otherwise keep the row that was operative immediately before it.

Suppose bench entry 40 tests `hollow` and reports “The drum made one turn. The tote left its seat partway through and was put back.” A release directive to ratify entry 40 keeps the current row. A report confirming that the tote stayed seated for the entire completed turn would make the hollow row operative under the same directive.

`planner.scans.receipt_rows(path)` is a supplied helper that transcribes both rows, keyed by `filled` and `hollow`. It leaves interpretation of the handover to the planner. `planner.scans.isolated_pins(path)` returns the pin IDs positively isolated on a standard collar scan.
