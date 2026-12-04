Northbridge Health Plan is retiring its vendor claim editor, ClaimEdit Pro 7, which was deployed on 2026-09-30 and configured for policy CEP-4.1. Policy CEP-4.2 has governed edit cycles since 2026-10-01, and two bulletins have amended it since then.

Build the plan's replacement editor in `/app/editor`, a Python package, so that the 2026-10-31 cycle can be released on it. It must implement CEP-4.2 and the bulletins in force. Where they say nothing, it must behave exactly as the deployed vendor editor does.

- `/app/policy/`: CEP-4.2 and its bulletins
- `/app/docs/`: the vendor's configuration guide for the deployed editor
- `/app/appeals/`: the appeals log, with the cycle data for each appealed claim
- `/app/data/`: the Chicago regional batch of the 2026-10-31 cycle, with the claim history, medical review findings, edit tables and reference lists
- The deployed vendor editor runs as a test service at `$LEGACY_EDITOR_URL` (`GET /` there explains its use). It returns its own decisions for any cycle directory you send it. Its source code is not available.

Requirements:

- The plan runs the new editor as `cd /app && python3 -m editor --data <cycle directory> --out <decisions.csv>` on every regional batch of the cycle. Each regional directory has the same layout as `/app/data`.
- The output is a CSV with the header `claim_id,line_no,decision,edit_code` and one row for every line of every claim in the batch file. `decision` is `ALLOW`, `DENY` or `NONE` (CEP-4.2 section 8). `edit_code` is `PTP`, `MUE` or `ADDON` on `DENY` rows, and empty otherwise.
- The editor must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per batch.

Only the contents of `/app/editor` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
