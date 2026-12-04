Ridgeway Film Archive is returning crates from a temporary exhibition. Packing and receiving recorded handovers separately. The return desk needs a list of filings and rack moves for each shift.

Build a program in `/app/planner` that reads a scenario directory and writes a plan. Apply [the custody guide](/app/materials/custody-evidence.md) to determine which batches can be filed and their controlling record IDs. Follow [the return desk handbook](/app/materials/return-desk.md) for the action format, state transitions and release target. A training scenario is in `/app/data/`.

The run command is `cd /app && python3 -m planner --scenario <directory> --out <actions.jsonl>`. The planner must work offline with Python 3.12 and finish within 60 seconds per scenario. Pandas 2.2.3 is available. The verifier receives all of `/app/planner`, so put any helpers and runtime data you add in that package.

The verifier replays the actions and grades each crate's closing record. You have 10800 seconds to complete the task. Do not use online task-specific solutions or hints.
