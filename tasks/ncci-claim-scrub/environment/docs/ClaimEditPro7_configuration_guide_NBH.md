# ClaimEdit Pro 7: configuration guide, Northbridge Health Plan

| | |
|---|---|
| Vendor | Meridian Claim Systems |
| Product | ClaimEdit Pro 7, professional pre-payment editor |
| Customer profile | NBH-PROF, configured for CEP-4.1 |
| Document revision | 2026-07-15 |

This guide describes how the editor deployed for Northbridge Health Plan processes one cycle. It was written for the CEP-4.1 profile.

---

## 1. Inputs

1.1 The editor reads one cycle directory:
- `claims/batch_*.json` and `claims/history_*.json`;
- `reviews/medical_review.csv`;
- `tables/ptp_edits.csv`, `tables/mue_values.csv` and `tables/addon_codes.csv`.

The tables are read from the cycle directory on every run; nothing is cached between runs.

1.2 Units are whole numbers.

1.3 **Modifiers.** The editor reads every modifier listed on a line. Modifier codes are matched exactly as keyed; the editor does not change their case or remove spaces.

## 2. Claim versions

2.1 Claims are linked into families through `original_claim_id`, across the batch and the history extract. A claim whose `original_claim_id` names a claim in neither file is treated as an original.

2.2 The active claim is the family member with the latest `received_at`. Values are compared as written (ISO 8601 text).

2.3 When two members of a family have the same `received_at`, the claim keyed first (the lower claim number) is the active one.

2.4 If the active claim is a void, the family has no active claim. Lines of inactive claims and voids are reported as `NONE`.

## 3. Context

3.1 An encounter is the member, the claim's rendering NPI and the date of service. Line-level rendering NPIs are informational only.

3.2 History lines are used only when `line_status` is `PAID`.

3.3 History lines count their billed `units` toward MUE totals.

## 4. PTP edits

4.1 A PTP row applies from its `effective_date` through its `deletion_date`, both inclusive.

4.2 Bypass modifiers are 59, XE, XP, XS, XU and 25, each counting only when medical review supports it. LT and RT also bypass, without review.

4.3 Modifier indicator 9 edits are never applied. Indicator 0 edits cannot be bypassed.

4.4 A column-1 line that has itself been denied under PTP does not trigger the edit.

## 5. Medical review findings

5.1 When a line and modifier have several findings, the editor uses the last one in the file.

5.2 A line and modifier with no finding are treated as not supported.

## 6. MUE edits

6.1 The MUE row is chosen by date of service. MAI 1 compares each line on its own. MAI 2 and 3 total the units for the encounter and code, leaving out lines denied under PTP.

6.2 Modifier 50 doubles a line's MUE units.

## 7. Add-on edits

7.1 An add-on line needs a primary code in its encounter. A primary that was denied under PTP or MUE does not count. An add-on denial never disqualifies another add-on's primary.

## 8. Output

8.1 One CSV row per batch line: `claim_id,line_no,decision,edit_code`, sorted by claim ID and then line number.
