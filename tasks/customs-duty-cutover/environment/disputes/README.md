# Broker disputes

`disputes_log.csv` lists audit findings that a broker disputed in the last three weeks, and how Kestrel's Trade Compliance team resolved each one. An audit finding is raised when the amount DutyCalc 5 computed differs from the amount the broker filed.
- `outcome` is `UPHELD` when the broker was right (DutyCalc 5's amount was wrong under the current documents), or `REJECTED` when DutyCalc 5's amount was right.
- `final_amount` is the correct amount.
- `line_no` is empty for an entry-level fee.
- `reason` is the team's explanation.

Only the disputed amount was reviewed. `case_directory` holds a batch with just that entry, in the same layout as `/app/data`.
