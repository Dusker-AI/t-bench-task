Northgate Telecom terminates international voice calls for other carriers and invoices each of these customers monthly. Since 2018 its Carrier Billing team has rated every customer's calls with TariffLine 6, a wholesale rating engine from Corvane Systems. Northgate is retiring TariffLine 6.

Build the replacement in `/app/carrierbill`, a Python package. It must apply Northgate's carrier billing policy NGT-BIL-2026. Wherever the policy leaves a detail to the billing system, it must give exactly the result TariffLine 6 gives.

- `/app/policy/`: NGT-BIL-2026
- `/app/agreements/`: the Wholesale Voice Interconnect Agreement standard terms and their amendments
- `/app/surcharges/`: the Surcharge Schedule 2026 and its amendment
- `/app/calendar/`: the time bands and the billing calendar
- `/app/fx/`: the FX Policy and Northgate's FX rate table
- `/app/docs/`: the vendor's configuration guide for TariffLine 6
- `/app/disputes/`: billing disputes resolved recently, each with a one-customer period
- `/app/data/`: the October 2026 billing period of one customer (`README.md` there describes the files)
- TariffLine 6 itself runs as a test service at `$TARIFFLINE_URL` (`GET /` there explains its use). It returns its own rated calls and invoice for any billing period directory you send it. Its source code is not available.

Requirements:

- Carrier Billing runs the package as `cd /app && python3 -m carrierbill <period directory> --out <invoice.json>`, once for each customer's billing month. Each directory has the same layout as `/app/data`.
- The output is the invoice file of NGT-BIL-2026 section 3: every call of the period rated, the invoice lines, the surcharge lines and the total.
- The package must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per period. When the billing team runs it, it can read only `/app/carrierbill` and the period directory, so copy any reference data it needs into the package.

Only the contents of `/app/carrierbill` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
