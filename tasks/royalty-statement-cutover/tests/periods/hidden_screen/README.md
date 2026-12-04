# Period directory: field dictionary

A period directory holds one catalog's royalty period: the writer master, the writers' agreement schedules, the works
with their split sheets, the releases, and the income Harrow Lane received in the period.

| File | Contents |
|---|---|
| `period.json` | `period_id`, `catalog`, `period_start`, `period_end`, `statement_date`, and `income_files`: the period's income files, each with its `path` and `source` (`DSP`, `PRO`, `SYNC` or `SUBPUB`) |
| `writers.csv` | the writer master: `ipi` (11-digit IPI name number), `name`, `residence` (ISO country code), `treaty_certificate` (`Y` if a valid treaty certificate, Form W-8BEN, is on file), `carried_forward` (the balance carried forward from the writer's last statement) |
| `agreements.csv` | the writers' agreement schedules: `agreement_id`, `writer_ipi`, `signed_date`, `mechanical_pct` and `performance_pct` (the writer's royalty percentages), `unrecouped_balance` (advances not yet recouped at the start of the period), `cross_collateralised_with` (the agreement this one is cross-collateralised with; blank if none) |
| `works.csv` | `work_id`, `title`, `iswc` |
| `splits.csv` | the split sheet of every work, one row per party, in split-sheet order: `work_id`, `role` (writers: `CA` composer/author, `C` composer, `A` author; publishers: `E`), `ipi`, `name`, `share`, `agreement_id` (the writer's agreement that covers the work; blank on publisher rows) |
| `releases.csv` | `release_id`, `title`, `artist`, `release_date`, `controlled` (`Y` for a Controlled Release under clause 7 of the writer agreement), `controlled_compositions` (the number of Controlled Compositions on the release) |
| `income/dsp_mechanicals.csv` | mechanical income: `line_id`, `work_id`, `release_id`, `service`, `config` (`CD`, `VINYL`, `DPD` permanent download, or `STREAM`), `sale_month` (`YYYY-MM`), `units`, `playing_time` (`m:ss`), `amount` |
| `income/pro_performance.csv` | the publisher's performance income from the performing rights organisations: `line_id`, `work_id`, `society`, `performance_period` (`YYYYQn`), `source`, `amount` |
| `income/sync_licences.csv` | synchronisation fees: `line_id`, `licence_id`, `work_id`, `licensee`, `media`, `licence_date`, `received_date`, `fee` |
| `income/subpublisher_statements.csv` | income from foreign sub-publishers: `line_id`, `subpublisher`, `territory`, `work_id`, `income_type` (`MECH`, `PERF` or `PRINT`), `statement_period_end`, `received_date`, `currency`, `amount` (in `currency`) |

- Unit sales (`CD`, `VINYL`, `DPD`) are reported in units, with the recording's playing time; Harrow Lane computes
  their receipts. On a `STREAM` row, `amount` is the mechanical royalty reported for the work and `units` is the
  number of streams.
- A writer's `share` is the writer's share of the work, written as a percentage (`50`, `33.33`, `12.5%`) or as a
  fraction (`1/3`). The writer rows of a split sheet share 100% of the work.
- Publisher rows show who holds the publisher share of the work. They are for information: the income files report
  Harrow Lane's receipts for the whole work, and writers are paid on those receipts.
- Money amounts without a currency are in US dollars.
