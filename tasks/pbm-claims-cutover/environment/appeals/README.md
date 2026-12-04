# Pharmacy and member appeals

`appeals_log.csv` lists claims from the last two audit cycles where a pharmacy or a member disputed RxAdjudicate 4's
result, and how Larkspur's Pharmacy Audit team resolved each one.
- `disputed_field` is the result field that was disputed.
- `outcome` is `OVERTURNED` when RxAdjudicate 4's value was wrong under the plan documents, or `UPHELD` when it was
  right.
- `final_value` is the correct value of the disputed field.
- `reason` is the team's explanation.

Only the disputed field was reviewed. `case_directory` holds a batch with just that claim, in the same layout as
`/app/data`.
