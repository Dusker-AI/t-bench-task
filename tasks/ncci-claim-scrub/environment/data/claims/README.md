# Claim files: field dictionary

Both files are JSON documents with a `claims` array. Claims are listed in the order the clearinghouse delivered them.

## Claim fields

| Field | Description |
|---|---|
| `claim_id` | Unique claim identifier assigned on receipt. |
| `frequency_code` | `1` original, `7` replacement, `8` void (see policy section 3). |
| `original_claim_id` | For frequency `7` and `8`: the claim being replaced or voided, which may be in either file. `null` for originals. |
| `received_at` | Receipt time, ISO 8601, with the submitting clearinghouse's UTC offset. |
| `adjudicated_at` | History file only: when the claim was finalized (UTC). |
| `member_id` | Plan member identifier. |
| `billing_npi` | Billing (pay-to) provider, usually a group NPI. |
| `rendering_npi` | Claim-level rendering practitioner. |
| `place_of_service` | CMS place-of-service code. |
| `diagnosis_codes` | ICD-10-CM codes. |
| `claim_note` | Optional free text from the submitter. |
| `lines` | Service lines (see below). |

## Line fields

| Field | Description |
|---|---|
| `line_no` | Line number within the claim, starting at 1. |
| `dos` | Date of service (YYYY-MM-DD). |
| `hcpcs` | CPT/HCPCS procedure code. |
| `modifiers` | Procedure modifiers in billed order, as keyed by the clearinghouse. May be empty. |
| `units` | Billed units of service. |
| `charge` | Billed charge (USD). |
| `rendering_npi` | Line-level rendering practitioner when it differs from the claim level, otherwise `null`. |
| `line_status` | History file only: `PAID` or `DENIED`. |
| `paid_units` | History file only: units allowed when the line was adjudicated (`0` for denied lines). |

## Medical review findings

`reviews/medical_review.csv` lists the medical review unit's findings on bypass modifiers, one row per review, in `review_id` order:

| Column | Description |
|---|---|
| `review_id` | Review identifier. |
| `claim_id`, `line_no` | The batch line reviewed. |
| `modifier` | The modifier reviewed. |
| `finding` | `SUPPORTED` or `NOT_SUPPORTED`: whether the record supports the modifier. |
| `reviewer` | Reviewer ID. |
| `reviewed_at` | When the finding was recorded (UTC). A re-review adds a row; earlier rows are never edited. |

Reference lists of providers, modifiers and procedure codes are in `reference/`. `tables/x_modifier_codes.csv` is Attachment A of bulletin B-2026-10B.
