Brightwater Pantry Co. makes packaged foods. Its retail customers deduct trade-promotion allowances from their invoice payments and send Brightwater a claim, with backup, for each deduction. Since 2017 Brightwater's Deductions team has validated every claim with ClaimLedger 5, a deduction engine from Tessaline Systems: the supported part of a claim is approved and the rest is disputed. Brightwater is retiring ClaimLedger 5.

Build the replacement in `/app/dedcheck`, a Python package. It must apply Brightwater's deduction settlement policy BWP-DED-2026. Wherever the policy leaves a detail to the deduction system, it must give exactly the result ClaimLedger 5 gives.

- `/app/policy/`: BWP-DED-2026
- `/app/agreements/`: the Customer Trade Agreement standard terms and their amendments
- `/app/notes/`: the Deductions team's Deduction Policy Notes
- `/app/master/`: Brightwater's item master and price list
- `/app/docs/`: the vendor's configuration guide for ClaimLedger 5
- `/app/disputes/`: settlement disputes resolved recently, each with a one-retailer batch
- `/app/data/`: the deduction batch one retailer sent in October 2026 (`README.md` there describes the files)
- ClaimLedger 5 itself runs as a test service at `$CLAIMLEDGER_URL` (`GET /` there explains its use). It returns its own settlement for any batch directory you send it. Its source code is not available.

Requirements:

- The Deductions team runs the package as `cd /app && python3 -m dedcheck <batch directory> --out <settlement.json>`, once for each retailer's monthly batch. Each directory has the same layout as `/app/data`.
- The output is the settlement file of BWP-DED-2026 section 3: every claim settled, with its deal lines, and the retailer totals.
- The package must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per batch. When the Deductions team runs it, it can read only `/app/dedcheck` and the batch directory, so copy any reference data it needs into the package.

Only the contents of `/app/dedcheck` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
