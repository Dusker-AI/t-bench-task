# Dusker AI terminal benchmarks

Four tasks ask a solver to plan a sequence of moves or bookings. Seven ask it to replace a legacy service using policy documents, sample records, and queries to the running service. Each task runs independently in Harbor and awards a binary score after testing the submitted Python package on visible and hidden inputs.

| Task | What the submission must do |
| --- | --- |
| [Archive crate returns](tasks/archive-crate-returns/instruction.md) | Reconcile custody records and schedule crate filings and rack moves. |
| [Broadcast makegood queue](tasks/broadcast-makegood-queue/instruction.md) | Read signed airchecks and schedule replacement spots under sponsor-spacing rules. |
| [Carousel bay release](tasks/carousel-bay-release/instruction.md) | Interpret clearance slips and plan warehouse tote transfers. |
| [Carrier interconnect cutover](tasks/carrier-interconnect-cutover/instruction.md) | Rate calls and calculate monthly customer invoices. |
| [Customs duty cutover](tasks/customs-duty-cutover/instruction.md) | Calculate import duties and entry fees under successive tariff notices. |
| [NCCI claim scrub](tasks/ncci-claim-scrub/instruction.md) | Apply updated claim-editing policy to individual medical claim lines. |
| [Parcel rate cutover](tasks/parcel-rate-cutover/instruction.md) | Calculate package charges under a carrier agreement and its bulletins. |
| [PBM claims cutover](tasks/pbm-claims-cutover/instruction.md) | Adjudicate pharmacy claims under amended plan and pricing rules. |
| [Rehearsal slot exchange](tasks/rehearsal-slot-exchange/instruction.md) | Resolve approvals and order rehearsal exchanges within occupancy and staffing limits. |
| [Royalty statement cutover](tasks/royalty-statement-cutover/instruction.md) | Calculate writer earnings, recoupment, withholding, and payable balances. |
| [Trade deduction cutover](tasks/trade-deduction-cutover/instruction.md) | Settle retailer claims against eligible deals and reconcile retailer totals. |

## Reproduce a score

The recorded baselines used Harbor 0.22.0 and Docker with Compose. Start Docker, then run the following from the repository root with `uv` installed. The first build downloads the base image and Python dependencies.

```sh
uv tool install --python 3.12 'harbor==0.22.0'
harbor run -p tasks/archive-crate-returns -a oracle -o ../terminal-bench-runs
harbor run -p tasks/archive-crate-returns -a nop -o ../terminal-bench-runs
```

The oracle installs the reference solution and should earn 1. The nop run grades the untouched starter and should earn 0. To run all 11 tasks with two trials at a time, replace `-p tasks/archive-crate-returns` with `-p tasks -n 2` in both commands. Open a trial's `verifier/details.json` to see which cases passed.

## Task layout

Each `task.toml` declares the submitted package and resource limits. Harbor builds the participant's container from `environment/`. The seven legacy replacement tasks also start a service defined in that directory's Compose file. The oracle runs `solution/solve.sh`, and a separate verifier runs `tests/test.sh` against the submitted package.

## Recorded jobs

Each task keeps its results in `jobs/`. All 11 reference solutions earned 1 and all 11 starters earned 0. The records in `jobs/packaged-oracle/` and `jobs/packaged-nop/` include the verifier details and the task digest from the Harbor trial lock. Run this check to confirm that every recorded baseline matches the task files in your checkout. It also runs on GitHub pushes and pull requests.

```sh
uv run --python 3.12 scripts/check_baselines.py
```

After changing a task, run both baselines again. For each completed trial, take `task_digest` and `task_version` from `task.digest` and `task.version` in its `lock.json`. Refresh the matching result record and its two verifier files from that same trial.

### Historical model evaluations

Six of the 11 tasks have scored Claude Opus 5.5 evaluations or replays. For each of those six, the table shows one archived run or cohort. A full pass means the submission earned a reward of 1. Task revisions and evaluation methods vary across rows.

| Task | Full passes / scored trials | Recorded evidence |
| --- | --- | --- |
| Archive crate returns | 2 / 5 | [Five sandbox submissions dated November 26](tasks/archive-crate-returns/jobs/) |
| Broadcast makegood queue | 4 / 5 | [Five v1.0.1 dry runs, a–e](tasks/broadcast-makegood-queue/jobs/) |
| Carousel bay release | 1 / 1 | [Completed v1.5.2 smoke trial](tasks/carousel-bay-release/jobs/opus55-max-v152-smoke/result.json) |
| Carrier interconnect cutover | No model run recorded | [Baseline jobs only](tasks/carrier-interconnect-cutover/jobs/) |
| Customs duty cutover | No valid score | [All five attempts stopped for insufficient API credit](tasks/customs-duty-cutover/jobs/opus55-max-r1-INVALID-billing/result.json) |
| NCCI claim scrub | 1 / 5 | [Second Harbor job](tasks/ncci-claim-scrub/jobs/opus55-max-r2/result.json) |
| Parcel rate cutover | 2 / 5 | [First Harbor job](tasks/parcel-rate-cutover/jobs/opus55-max-r1/result.json) |
| PBM claims cutover | No model run recorded | [Baseline jobs only](tasks/pbm-claims-cutover/jobs/) |
| Rehearsal slot exchange | 2 / 5 | [Five previous submissions replayed on v1.0.1](tasks/rehearsal-slot-exchange/jobs/) |
| Royalty statement cutover | No model run recorded | [Baseline jobs only](tasks/royalty-statement-cutover/jobs/) |
| Trade deduction cutover | No model run recorded | [Baseline jobs only](tasks/trade-deduction-cutover/jobs/) |

The carousel follow-up cohort stopped for insufficient credit, and the first NCCI job timed out during setup. The pass counts above exclude both interrupted jobs.
