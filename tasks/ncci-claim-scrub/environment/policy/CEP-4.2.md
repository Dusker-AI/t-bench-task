# Northbridge Health Plan: Professional Claim Editing Policy

| | |
|---|---|
| Document | CEP-4.2 |
| Owner | Payment Integrity, Claim Editing |
| Applies to | Professional claims (837P / CMS-1500) in the pre-payment edit cycle |
| Effective | Edit cycles on or after 2026-10-01, for every line edited in those cycles, whatever its date of service |
| Supersedes | CEP-4.1 |
| Amended by | The bulletins in `bulletins/` |

This policy is the specification of the plan's pre-payment claim editor.

---

## 1. Scope and authority

1.1 The editor applies four groups of logic, in this order: claim version resolution (section 3), procedure-to-procedure edits (section 5), medically unlikely edits (section 6), and add-on code edits (section 7).

1.2 The editor uses only the plan's own tables in `tables/`. The plan does not load the national NCCI or MUE files directly. Where national edits differ from the plan's tables, the plan's tables win. A code that does not appear in a table is not subject to that table's edits.

1.3 Other systems handle eligibility and benefits, prior authorization, timely filing, pricing and fee schedules, place-of-service validation, diagnosis-to-procedure edits, provider enrollment, and coordination of benefits. These are out of scope for the editor. Diagnosis codes, charges, place of service, and free-text notes on a claim do not affect any edit in this policy.

1.4 **Authority.** This policy and the bulletins in force govern every behaviour they address. A bulletin governs over this policy from its effective point, and a later bulletin governs over an earlier one on the same point. For any behaviour that neither this policy nor a bulletin addresses, the claim editor deployed on 2026-09-30 (ClaimEdit Pro 7) is plan policy, and its behaviour must be kept. The vendor's configuration guide describes that editor but has not been maintained; where the guide and the deployed editor differ, the deployed editor's behaviour counts.

## 2. Definitions

2.1 **Batch claim / batch line:** a claim or claim line in the current cycle's batch file. **History claim / history line:** a claim or claim line in the history extract. History claims were adjudicated in earlier cycles. Each history line carries a final `line_status` (`PAID` or `DENIED`) and the `paid_units` allowed when it was adjudicated.

2.2 **Date of service (DOS):** every line carries its own `dos`, and edits use the line's DOS.

2.3 **Rendering provider of a line:** the line's `rendering_npi` when present, otherwise the claim's `rendering_npi`. The billing provider (`billing_npi`) is not used by this policy.

2.4 **Encounter:** lines with the same `member_id`, rendering provider, and DOS form an encounter.

2.5 **Receipt time:** `received_at`, the moment the plan received the claim, written in ISO 8601 with the submitting clearinghouse's UTC offset.

## 3. Claim version resolution

3.1 **Frequency codes:**

| Code | Meaning |
|---|---|
| `1` | Original claim |
| `7` | Replacement of a prior claim |
| `8` | Void (cancellation) of a prior claim |

Replacement and void claims name the claim they act on in `original_claim_id`.

3.2 **Claim family:** the set of claims linked to each other through `original_claim_id`, directly or through other family members. A family can span the batch and the history extract. A claim with no links forms a family of one.

3.3 **Active claim:** order each family by receipt time.
- If the family's latest claim is a void, the family has no active claim.
- Otherwise, the family's latest claim is its only active claim.

All other claims in the family are inactive.

3.4 Lines on inactive claims and on void claims are ignored by every edit in this policy.

3.5 History decisions are final, so history lines are never re-edited. They are used only as context (section 4). History lines with `line_status` `DENIED` are ignored.

## 4. Edit context and order of evaluation

4.1 The **context** of a batch line is every line in its encounter that is on an active claim, from the batch or the history. It includes the batch line itself and excludes lines ignored under sections 3.4 and 3.5.

4.2 Only batch lines receive decisions. The steps run in this order:
1. PTP edits (section 5) for all batch lines.
2. MUE edits (section 6).
3. Add-on edits (section 7).

A line denied in one step keeps that step's denial code and is skipped by the later steps.

## 5. Procedure-to-procedure (PTP) edits: `tables/ptp_edits.csv`

5.1 Each row pairs a **column 1** code with a **column 2** code.

5.2 A row applies to a line when `effective_date` ≤ DOS, and either `deletion_date` is blank or DOS < `deletion_date`.

5.3 **`modifier_indicator`:**

| Value | Meaning |
|---|---|
| `0` | The edit cannot be bypassed. |
| `1` | The edit is bypassed when the column 2 line carries a PTP-associated modifier (5.4) that medical review supports (5.5). |
| `9` | The edit is inactive and never applied. |

5.4 **PTP-associated modifiers** are 59, XE, XP, XS, and XU. Modifier 25 is also PTP-associated when it is on a column 2 line whose code is an evaluation and management (E/M) code, 99202–99499. No other modifier bypasses an edit.

5.5 **Medical review:** a PTP-associated modifier counts only when the medical review finding for that batch line and modifier is `SUPPORTED`. Findings are in `reviews/medical_review.csv`. A re-review adds a new row and never edits an earlier one; when a line and modifier have more than one finding, the finding with the latest `reviewed_at` governs. A line and modifier with no finding are not supported. Medical review applies the plan's documentation standards; the editor only reads the findings.

5.6 A batch line is denied with code `PTP` when all of these hold for an applicable row:
- the line's code is column 2;
- the column 1 code is on another line in its context; and
- the edit is not bypassed.

A context line counts as the column 1 partner regardless of its own decision.

## 6. Medically unlikely edits (MUE): `tables/mue_values.csv`

6.1 **Value:** each row gives the MUE value and MUE adjudication indicator (`mai`) for a code over the dates `effective_date` to `end_date`, inclusive. Use the row whose dates contain the line's DOS. A code with no such row has no MUE.

6.2 **MUE units:**
- A batch line's MUE units are its `units`.
- A history line's MUE units are its `paid_units`.
- A line carrying modifier 50 (bilateral) counts double.

6.3 **MAI 1 (line edit):** each batch line is compared with the MUE value on its own. If its MUE units exceed the value, it is denied with code `MUE`.

6.4 **MAI 2 and MAI 3 (date-of-service edits):** for each encounter and code, total the MUE units of the context lines with that code, leaving out batch lines denied under section 5. If the total exceeds the MUE value, every batch line with that code in the encounter that is not already denied is denied with code `MUE`.

## 7. Add-on codes: `tables/addon_codes.csv`

7.1 An add-on code is payable only with one of its primary codes in the same encounter. `primary_codes` lists the eligible primary codes, separated by spaces.

7.2 A batch add-on line is denied with code `ADDON` unless its context contains a line with one of its primary codes that was not denied under section 5 or 6.

## 8. Decisions

8.1 Each batch line receives exactly one decision:

| Decision | When |
|---|---|
| `NONE` | The line is on an inactive claim or a void claim. These lines are not adjudicated. |
| `DENY` | The line was denied. Report the denial code of the step that denied it (`PTP`, `MUE`, or `ADDON`). |
| `ALLOW` | Every other line. |

## 9. Revision history

| Version | Date | Change |
|---|---|---|
| 4.2 | 2026-10-01 | Q4 2026 table refresh (PTP and MUE). 1.4 added. 5.4 and 5.5 rewritten; medical review findings replace fax review. 2.3 clarified. |
| 4.1 | 2026-07-01 | Q3 2026 table refresh. MUE unit counting rules added (6.2). |
| 4.0 | 2026-01-01 | A plan-specific PTP table replaces direct use of the national NCCI files. |
