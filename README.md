# Terminal benchmark tasks

Eleven standalone Harbor tasks cover operations planning and legacy software replacement. Each task includes a starter environment, a reference solution, and a verifier that grades the submitted Python package on visible and hidden inputs.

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

## Run the suite

With Docker Compose and the Harbor CLI available, run these commands from the repository root. The first build downloads the base image and Python dependencies.

```sh
harbor run -p tasks -a oracle -n 2 -o ../terminal-bench-runs
harbor run -p tasks -a nop -n 2 -o ../terminal-bench-runs
```

To run one task, replace `-p tasks` with its directory, for example `-p tasks/archive-crate-returns`. The oracle installs the reference solution and should earn 1 on each task. The nop run grades the untouched starter and should earn 0. Open a trial's `verifier/details.json` for per-case results.

## Task layout

Each `task.toml` declares the submitted package and resource limits. Harbor builds the participant's container from `environment/`. The seven legacy replacement tasks also start a service defined in that directory's Compose file. The oracle runs `solution/solve.sh`, and a separate verifier runs `tests/test.sh` against the submitted package.

## Recorded jobs

Each task keeps its results in `jobs/`. Open `jobs/packaged-oracle/result.json` and `jobs/packaged-nop/result.json` for the two checks of the packaged task. All 11 reference solutions earned 1 and all 11 starters earned 0. Each check includes the verifier's reward and case details.

Other job directories preserve historical results from the source tasks. Harbor jobs have a top-level `result.json` and individual trial results. Standalone runs record their model in `run.json` or `replay.json` when available. For example, the broadcast task has a [model run](tasks/broadcast-makegood-queue/jobs/dry-v101-d/run.json) and its [188-case verifier result](tasks/broadcast-makegood-queue/jobs/dry-v101-d/verifier/details.json).

Historical jobs can cover earlier task revisions. Replays and snapshot scores reuse submissions. The customs billing run, carousel follow-up cohort, and first NCCI model job carry an invalid-measurement flag because billing or setup failures interrupted them. Five early broadcast attempts had only process logs and yielded no recorded score.
