Northline Components uses six-detent transfer carousels to sort stock totes into outbound bays. The warehouse must queue the next set of transfers in advance. The submission desk returns no route or capacity checks.

Build a program in `/app/planner` to read a scenario and produce an action file that achieves the release target in [the shift handbook](/app/materials/shift-handbook.md). Use the certified commissioned routes in `/app/materials/installed.csv`. The route leads in that table are controller detent plus gate, so `3B` means controller detent 3 and gate B. It gives the physical pin and bay for each lead. A training scenario is in `/app/data/`. A shift may have [isolation cards](/app/materials/isolation-cards.md) and [witnessed clearance slips](/app/materials/clearance-slips.md).

The supplied `planner.scans.isolated_pins(path)` and `planner.scans.receipt_rows(path)` read all scenario scan formats, including cancelled marks and the alternate ink media. The clearance helper transcribes both candidates. Apply the handover to choose the operative one.

The run command is `cd /app && python3 -m planner --scenario <directory> --out <actions.jsonl>`. Use Python 3.12 with pandas 2.2.3 and Pillow 11.3.0 available. The planner must work offline within 60 seconds per scenario. The verifier receives only `/app/planner`. Put any static data and helper files needed at runtime inside the package.

The verifier replays the submitted actions and grades each tote's closing record. You have 10800 seconds to complete the task. Do not use online solutions or hints specific to this task.
