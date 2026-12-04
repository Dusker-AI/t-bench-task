Larkspur Health Plan audits the pharmacy claims its pharmacy benefit manager paid. Since 2023 its Pharmacy Audit team has re-adjudicated every paid claim with RxAdjudicate 4, a vendor adjudication engine. Larkspur is retiring RxAdjudicate 4.

Build the replacement in `/app/rxaudit`, a Python package. It must apply Larkspur's claims audit policy LHP-RX-2026. Wherever the policy leaves a detail to the adjudication system, it must give exactly the result RxAdjudicate 4 gives.

- `/app/policy/`: LHP-RX-2026
- `/app/plan/`: the Plan Design Summary 2026 and its amendments
- `/app/formulary/`: the LHP Formulary 2026
- `/app/pricing/`: the network pricing schedule and the compound policy
- `/app/docs/`: the vendor's configuration guide for RxAdjudicate 4
- `/app/appeals/`: appeals resolved recently, with each claim's batch data
- `/app/data/`: this cycle's batch from a Bellwether Pharmacy store (`README.md` there describes the files)
- RxAdjudicate 4 itself runs as a test service at `$RXADJ_URL` (`GET /` there explains its use). It returns its own results for any batch directory you send it. Its source code is not available.

Requirements:

- Pharmacy Audit runs the package as `cd /app && python3 -m rxaudit <batch directory> --out <results.csv>`, once for each pharmacy's batch. Each directory has the same layout as `/app/data`.
- The output is a CSV with the header `claim_id,ingredient_cost,dispensing_fee,deductible,copay,plan_paid,reject_code` and one row per claim (LHP-RX-2026 section 2). Amounts have two decimals; `reject_code` is blank on a paid claim.
- The package must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per batch. When Pharmacy Audit runs it, it can read only `/app/rxaudit` and the batch directory, so copy any reference data it needs into the package.

Only the contents of `/app/rxaudit` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
