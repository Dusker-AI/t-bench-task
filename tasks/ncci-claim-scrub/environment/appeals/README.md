# Appeals log

`appeals_log.csv` lists the appeals decided since 2026-10-17 on lines that the deployed editor decided.

- `outcome` is `OVERTURNED` when the editor's decision was wrong, or `UPHELD` when it was right.
- `final_decision` and `final_edit_code` give the correct result for the appealed line.
- `reason` is the appeals unit's explanation.

Only the appealed line was reviewed. Other lines in a case were not appealed.

`case_directory` holds the cycle data the editor saw for the claim, in the same layout as `/app/data`. Any version of the editor can be run on it:

    cd /app && python3 -m editor --data /app/appeals/cases/AP-26-0418 --out /tmp/AP-26-0418.csv
