# Carrier invoice audit disputes

`disputes_log.csv` lists packages where CPS's invoice and ShipRate 6's expected charge disagreed in the last two
weeks, and how Meridian's Transportation Finance team resolved each one.
- `outcome` is `OVERTURNED` when ShipRate 6's charge was wrong under the current Agreement and tariff, or `UPHELD`
  when it was right.
- `final_amount` is the correct charge.
- `reason` is the team's explanation.

Only the disputed charge was reviewed. `case_directory` holds a batch with just that package, in the same layout as
`/app/data`.
