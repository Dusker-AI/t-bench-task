# Harrow Lane Music Publishing: Writer Royalty Policy HLM-ROY-2026

| | |
|---|---|
| Document | HLM-ROY-2026 |
| Owner | Royalty department, Harrow Lane Music Publishing |
| Applies to | Writer royalty statements of every catalog Harrow Lane administers, for statement periods from 2025-07-01 |
| Effective | 2026-10-01 |

---

## 1. Authority

1.1 These documents govern every rule they state, applied to a period's files as 1.2 says:
- the Harrow Lane Standard Songwriter Agreement (2019 form) and its Amendments 1 to 3 (`/app/agreements/`), with each writer's schedule under it: royalty percentages, advances and cross-collateralisation (the period's `agreements.csv`) and Controlled Releases (the period's `releases.csv`);
- the Mechanical Rate Notices (`/app/notices/`);
- the Withholding Schedule 2026 (`/app/tax/`);
- the FX Policy and its month-end rate table (`/app/fx/`).

A later amendment prevails over an earlier document, to the extent the amendment says.

1.2 Some things these documents leave to the royalty system. The replacement must do them exactly as RoyaltyWorks 3, Harrow Lane's royalty system since 2019, does:
- how income files and split sheets are read;
- every calculation detail the documents leave open, including rounding, the order in which royalties are applied to recoup advances, how a split sheet whose shares do not total 100% is handled, and how balances are carried forward.

The documents' terms apply to a period's files as RoyaltyWorks 3 reads them. A Writer's Share (agreement clause 1.3), for example, is the share RoyaltyWorks 3 reads for the writer from the split sheet. Harrow Lane's writers have accepted the statements RoyaltyWorks 3 issued on that basis, and the replacement must not change them: a different reading would need a change to the writer agreements, not a new royalty system.

The vendor's RoyaltyWorks 3 guide has not been maintained. Where the guide and RoyaltyWorks 3 differ, RoyaltyWorks 3's behaviour counts.

1.3 RoyaltyWorks 3's HARROW-2026 profile was last updated in January 2025, for Amendment 1 and the 2025 Mechanical Rate Notice. It still runs the 2025 Mechanical Rate Notice for every sale, the print royalty of Amendment 1 (Amendment 2 was never loaded) and the synchronisation royalty of the 2019 form (Amendment 3 was never loaded). Where those differ from the documents in 1.1, the documents in 1.1 govern.

## 2. Statements

2.1 Every writer in a period's writer master (`writers.csv`) gets one statement for the period, even when the writer earned nothing in it.

2.2 A statement has:
- `earnings`: the writer's royalties on the period's income lines;
- `recoupment`: the part of the earnings applied to recoup the writer's unrecouped advances;
- `withholding`: the tax withheld (Withholding Schedule 2026);
- `payable`: the amount paid with the statement;
- `carried_forward`: the balance carried forward to the writer's next statement.

The balance of a statement is the `carried_forward` of the writer's last statement plus `earnings - recoupment - withholding`. It is either paid or carried forward (agreement clause 6.2), so `payable + carried_forward` is the balance.

2.3 The income lines of a period are processed one after another. A royalty applied to an advance reduces the agreement's unrecouped balance before the next line is processed. The unrecouped balances at the start of the period are in the period's `agreements.csv`.

2.4 Every amount is in US dollars, to the cent.

## 3. Statement file

3.1 The statements of one period are written as one JSON object:

```json
{
  "period_id": "HLM-US-2026H1",
  "statements": [
    {
      "writer_ipi": "00274835126",
      "earnings": "1234.56",
      "recoupment": "500.00",
      "withholding": "0.00",
      "payable": "734.56",
      "carried_forward": "0.00",
      "lines": [
        {"line_id": "M2544098", "work_id": "HLW107401", "royalty": "21.66"}
      ]
    }
  ]
}
```

3.2 `lines` has one entry for each income line on which the writer earns a royalty: the line's `line_id`, its `work_id` and the writer's `royalty` on the line.

## 4. Revision history

| Version | Date | Change |
|---|---|---|
| HLM-ROY-2026 | 2026-10-01 | Amendments 2 and 3, the 2026 Mechanical Rate Notice and the Withholding Schedule 2026; sections 1.2 and 3 added for the RoyaltyWorks 3 replacement. |
| HLM-ROY-2025 | 2025-01-01 | Amendment 1 and the 2025 Mechanical Rate Notice. |
| HLM-ROY-2019 | 2019-07-01 | Writer statements on RoyaltyWorks 3. |
