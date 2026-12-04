Harrow Lane Music Publishing pays its songwriters twice a year. Since 2019 its Royalty department has computed every writer's statement with RoyaltyWorks 3, a royalty accounting engine from Calder Ledger Systems. Harrow Lane is retiring RoyaltyWorks 3.

Build the replacement in `/app/royalties`, a Python package. It must apply Harrow Lane's writer royalty policy HLM-ROY-2026. Wherever the policy leaves a detail to the royalty system, it must give exactly the result RoyaltyWorks 3 gives.

- `/app/policy/`: HLM-ROY-2026
- `/app/agreements/`: the Standard Songwriter Agreement (2019 form) and its amendments
- `/app/notices/`: the Mechanical Rate Notices
- `/app/tax/`: the Withholding Schedule 2026
- `/app/fx/`: the FX Policy and the month-end rate table
- `/app/docs/`: the vendor's configuration guide for RoyaltyWorks 3
- `/app/queries/`: writer statement queries resolved recently, each with a one-writer period
- `/app/data/`: the January-June 2026 period of the main US catalog (`README.md` there describes the files)
- RoyaltyWorks 3 itself runs as a test service at `$ROYALTYWORKS_URL` (`GET /` there explains its use). It returns its own statements for any period directory you send it. Its source code is not available.

Requirements:

- The Royalty department runs the package as `cd /app && python3 -m royalties <period directory> --out <statements.json>`, once for each catalog's period. Each directory has the same layout as `/app/data`.
- The output is the statement file of HLM-ROY-2026 section 3: one statement for each writer in the period's `writers.csv`, with the writer's royalty on each income line. Amounts have two decimals.
- The package must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per period. When the Royalty department runs it, it can read only `/app/royalties` and the period directory, so copy any reference data it needs into the package.

Only the contents of `/app/royalties` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
