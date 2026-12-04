# Sortation shift handbook

## H1. Intake

Each scenario directory supplies a UTF-8 JSON file named `shift.json` and any scans it references. Identifiers are case-sensitive. Window positions follow the order of the `windows` array. Each scenario has one to four windows and at most six carousels. Each carousel has at most nine totes and a maximum of six cycles in any one window.

| Top-level field | Meaning |
|---|---|
| `windows` | Array of unique window IDs in chronological order. |
| `carousels` | Array of carousel records. |
| `totes` | Array of tote records. |

| Carousel field | Meaning |
|---|---|
| `id` | Unique machine identifier in the commissioning packet. |
| `start_detent` | Initial detent, an integer from 0 through 5. |
| `bay_capacity` | Number of totes each physical bay can hold, keyed by bay identifier. Bays begin empty. |
| `windows` | Object keyed by window ID. Each value contains a nonnegative integer `cycles`, an array `drain` of bay IDs, and optionally `isolation_card` or `clearance_card`, the filenames of current scans in the scenario directory. A booking with a clearance card can also list its `draft_stamp` and a sequential `handover`. See [isolation cards](isolation-cards.md) and [clearance slips](clearance-slips.md). |

| Tote field | Meaning |
|---|---|
| `id`, `carousel` | Unique tote ID and its assigned carousel. |
| `bay` | Intended physical outbound bay. |
| `first`, `last` | Inclusive first and last windows for loading this tote. |
| `points` | Positive whole-number priority earned on correct delivery. |
| `docket` | Positive rank unique on the assigned carousel. |

## H2. Action file

Write one UTF-8 JSON object per line. Blank lines, whitespace, property order and extra properties are immaterial. All fields shown below are strings, and `gate` must be `A` or `B`. A file with no actions is valid. An unreadable file or an invalid action object fails that scenario.

```jsonl
{"window":"RUN-7","carousel":"CT-84","op":"jog"}
{"window":"RUN-7","carousel":"CT-84","op":"load","tote":"T-78","gate":"A"}
```

When the booking has a `clearance_card`, include a `stamp` string on each load. It is the five digits from the row operative after the booking's handover, including leading zeros. Outside a clearance window, the stamp has no effect.

The desk replies to no action. The desk groups by window ID, then replays windows in chronological order and actions in file order inside each window. Unknown windows or carousels have no effect.

## H3. Transfer and collection

Carousels run independently. At the start of each window, empty the bays named in that carousel's `drain` array. This frees space without changing any tote's recorded delivery. The remaining bays retain their contents. The carousel's cycle allowance refreshes. Its detent carries forward unchanged.

If the carousel has cycles remaining, each `jog` or `load` consumes one cycle and advances the detent by one modulo six. A `jog` moves no tote. A `load` attempts a transfer from the detent **before** the advance, using the indicated gate and installed route. The attempt can move a tote only when it names an open tote on this carousel within its intake window, the physical pin is available, the actual bay has room and any current clearance stamp matches. Other `load` attempts still consume a cycle and advance the motor. Attempts after the cycle allowance is spent do nothing.

A tote that lands occupies one position in that bay. It closes permanently, even if it landed in the wrong bay. A wrong landing leaves a misrouted record and can block another tote until that bay drains. If the actual bay is full, the tote stays open. There is no return or redo action for a landed tote.

The certified `installed.csv` table identifies which physical pin and bay each detent and gate reaches. Its rows incorporate the last commissioning closeout. Isolation cards apply after that mapping.

## H4. Release target

In each carousel, maximize total points from correct deliveries. A plan should avoid wrong landings. A jog uses the same cycle and advance as a wrong landing and preserves room and the affected tote.

Among maximum-point outcomes, make the settlement position list in ascending tote docket order as early as possible lexicographically. Use the position of the window in which each tote was delivered correctly. Use a position after the final window for an open tote. At the first difference, the earlier position wins.

The graded closing record for a correctly delivered tote is its delivered status and window. An open tote has open status. A misroute records its bay and window and fails that tote. Equivalent files producing the same target records are accepted.
