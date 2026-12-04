Juniper Community Radio needs a makegood queue for sponsors whose booked reads were missed or cut off. Review the signed airchecks and schedule the available replacements.

Build a planner in `/app/planner` and run it as `cd /app && python3 -m planner --scenario <directory> --out <actions.jsonl>`. Use [the aircheck guide](/app/materials/airchecks.md) for the evidence decision and [the traffic desk handbook](/app/materials/traffic-desk.md) for inputs, actions and scoring. A training packet is in `/app/data/`.

The starter already loads the packet and contains an exact scheduler for a supplied incident-to-report mapping. Implement `eligible_reports(shift, reports)` in `planner/eligibility.py` or replace the planner with an implementation of your choice. The verifier grades the replayed actions. Include all runtime files in `/app/planner`.

Use Python 3.12. The submitted planner runs offline and has 60 seconds per scenario. The solve budget is 10800 seconds.
