Kestrel Home Goods audits the customs entries its brokers file against the duties and fees it expects. Since 2021 those expected amounts have come from DutyCalc 5, a vendor duty engine. Kestrel is retiring DutyCalc 5.

Build the replacement calculator in `/app/dutycalc`, a Python package. It must apply Kestrel's customs audit policy CTP-2026. Wherever the policy leaves a calculation to the duty engine, it must give exactly the result DutyCalc 5 gives.

- `/app/policy/`: CTP-2026
- `/app/tariff/`: an extract of the Harmonized Tariff Schedule (HTS), with its Chapter 99 provisions
- `/app/notices/`: USTR notices published in the Federal Register
- `/app/fees/`: CBP's fiscal year 2026 user fee notice
- `/app/fx/`: CBP certified exchange rates and the conversion rule
- `/app/docs/`: the vendor's configuration guide for DutyCalc 5
- `/app/disputes/`: broker disputes resolved recently, with each entry's batch data
- `/app/data/`: a weekly export from Kestrel's Long Beach broker (`README.md` there describes the files)
- DutyCalc 5 itself runs as a test service at `$DUTYCALC_URL` (`GET /` there explains its use). It returns its own results for any batch directory you send it. Its source code is not available.

Requirements:

- Trade Compliance runs the calculator as `cd /app && python3 -m dutycalc <batch directory> --out <duties.csv>`, once for each broker's export. Each directory has the same layout as `/app/data`.
- The output is a CSV with the header `entry_no,line_no,code,amount`. It has one row per entry line and code with a non-zero amount, and one row per entry and fee with a non-zero amount, with `line_no` left empty (CTP-2026 section 3). `amount` is in US dollars with two decimals.
- The calculator must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per batch. When Trade Compliance runs it, it can read only `/app/dutycalc` and the batch directory, so copy any reference data it needs into the package.

Only the contents of `/app/dutycalc` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
