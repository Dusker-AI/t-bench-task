The Alder Theatre Festival needs to move rehearsal bookings into approved alternatives. Read the signed holder messages and produce an exchange plan.

Build a planner in `/app/planner` that runs as `cd /app && python3 -m planner --scenario <directory> --out <actions.jsonl>`. The [approval guide](/app/materials/approvals.md) explains which moves a holder has authorized. The [exchange desk handbook](/app/materials/desk.md) defines the scenario, replay and objective. The training packet is in `/app/data/`.

The starter loads a packet and includes an exact exchange planner for supplied approvals. Implement `authorized_moves(shift, reports)` in `planner/approvals.py` or replace the package. The verifier grades the state after replay. Put every runtime file in `/app/planner`.

Use Python 3.12. The submitted package runs offline with 60 seconds per scenario. The solve budget is 10800 seconds.
