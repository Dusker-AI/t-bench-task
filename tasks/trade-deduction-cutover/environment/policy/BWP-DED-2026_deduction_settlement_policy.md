# Brightwater Pantry Co.: Deduction Settlement Policy BWP-DED-2026

| | |
|---|---|
| Document | BWP-DED-2026 |
| Owner | Deductions team, Finance, Brightwater Pantry Co. |
| Applies to | Settlement of retailers' trade-promotion deduction claims received from 2026-07-01 |
| Effective | 2026-11-16 |

---

## 1. Authority

1.1 These documents govern every rule they state, applied to a batch's files as 1.2 says:
- the Customer Trade Agreement, standard terms (2024 edition), and its Amendments 1 and 2 (`/app/agreements/`), with each retailer's schedule (the batch's `retailer.json`), deal sheets (`deals.csv` and `deal_items.csv`) and deal amendments (`deal_amendments.csv`);
- Brightwater's item master and price list (`/app/master/`);
- the Deductions team's Deduction Policy Notes (`/app/notes/`).

A later amendment prevails over an earlier document, to the extent the amendment says.

1.2 Some things these documents leave to the deduction system. The replacement must do them exactly as ClaimLedger 5, Brightwater's deduction system since 2017, does:
- how claim files and backup files are read, including which deal numbers a claim references and how the item codes in a retailer's backup are normalised and matched to Brightwater's items;
- every calculation detail the documents leave open, including how amounts are rounded, how a claim's approved amount is allocated across the deals it references, how a deal's cap is drawn down across claims, and tie-breaks.

The documents' terms apply to a batch's files as ClaimLedger 5 reads them. The deals a claim is validated against (Customer Trade Agreement clause 5.1), for example, are the deals ClaimLedger 5 reads from the claim. Brightwater's retailers have accepted ClaimLedger 5's settlements on that basis: under the trade agreements a settlement that is not disputed within 60 days is final, and retailers reconcile their deductions against Brightwater's settlement notices. The replacement must not change those results: a different reading would need a change to the trade agreements, not a new deduction system.

The vendor's ClaimLedger 5 guide has not been maintained. Where the guide and ClaimLedger 5 differ, ClaimLedger 5's behaviour counts.

1.3 ClaimLedger 5's BRIGHTWATER-2026 profile was last updated in April 2026.
- It still runs the filing window and the write-off tolerance of the 2024 standard terms: Amendments 1 and 2 were never loaded.
- It does not read deal amendments (`deal_amendments.csv`). Until now the Deductions team corrected the settlements of amended deals by hand.
- Its price list is the one effective 2026-01-05: the list prices effective 2026-09-07 were never loaded.

Where these differ from the documents in 1.1, the documents in 1.1 govern.

## 2. Settlements

2.1 A batch directory holds the claims one retailer sent in one month. The replacement settles every claim in the batch's claim files.

2.2 For every claim, the settlement states:
- `claimed`: the claimed amount;
- `approved` and `disputed`: the part of the claim approved and the part disputed, so that `approved + disputed = claimed`;
- `written_off`: the part of the approved amount written off under the write-off tolerance (`0.00` if none);
- `reason`: the claim's reason code (2.3);
- `deals`: one line for each deal the claim is validated against, with the deal's `allowable` amount on the claim and the part of the approved amount `applied` to the deal.

2.3 Reason codes:

| Code | When |
|---|---|
| `AP` | The claim does not exceed its allowable amount (the total of its deals' allowable amounts). It is approved in full. |
| `WO` | The claim exceeds its allowable amount by no more than the write-off tolerance. It is approved in full, and the difference is written off. |
| `OA` | The claim exceeds its allowable amount by more than the write-off tolerance. The allowable amount is approved and the rest is disputed. |
| `NV` | No deal the claim references has an allowable amount. The whole claim is disputed. |

2.4 For each retailer, the settlement totals the batch's claims: the number of `claims`, and the `claimed`, `approved`, `disputed` and `written_off` amounts.

2.5 Every amount is in US dollars, to the cent.

## 3. Settlement file

3.1 The settlement of one batch is written as one JSON object. The values below show the format only.

```json
{
  "batch_id": "BWP-DED-202610-R2417",
  "claims": [
    {
      "claim_id": "MFM-2604417",
      "retailer_id": "R-2417",
      "claimed": "1520.40",
      "approved": "1498.10",
      "disputed": "22.30",
      "written_off": "0.00",
      "reason": "OA",
      "deals": [
        {"deal_no": "BP-26-4117318", "allowable": "1201.35", "applied": "1201.35"},
        {"deal_no": "BP-26-4120077", "allowable": "296.75", "applied": "296.75"}
      ]
    }
  ],
  "retailers": [
    {"retailer_id": "R-2417", "claims": 118, "claimed": "84213.55", "approved": "80112.40", "disputed": "4101.15",
     "written_off": "212.80"}
  ]
}
```

## 4. Revision history

| Version | Date | Change |
|---|---|---|
| BWP-DED-2026 | 2026-11-16 | Amendments 1 and 2, deal amendments in the batch files and the 2026-09-07 price list; sections 1.2, 2 and 3 added for the ClaimLedger 5 replacement. |
| BWP-DED-2024 | 2024-01-01 | Customer Trade Agreement standard terms (2024 edition). |
| BWP-DED-2017 | 2017-05-01 | Deduction settlement on ClaimLedger 5. |
