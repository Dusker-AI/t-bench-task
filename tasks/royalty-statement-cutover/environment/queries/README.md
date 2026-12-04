# Statement queries

`queries_log.csv` lists recent writer queries about RoyaltyWorks 3 statements, and how Harrow Lane's Royalty
department resolved each one.
- `disputed_field` is the statement field the writer queried.
- `outcome` is `OVERTURNED` when RoyaltyWorks 3's value was wrong under the documents, or `UPHELD` when it was right.
- `final_value` is the correct value of the disputed field.
- `resolution` is the department's explanation.

Only the disputed field was reviewed. `case_directory` holds a period directory with just that writer, in the same
layout as `/app/data`.
