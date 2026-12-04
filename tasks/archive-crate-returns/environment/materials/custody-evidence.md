# Custody evidence

Packing and receiving each maintain a separate JSON Lines ledger. Each record has a unique string `id`, a `batch` ID, an `attempt` ID, an integer `revision`, a `status` of `signed` or `preview`, and a plain-English `note`. Revisions are unique within a ledger for the same batch and attempt. File order has no authority. Each batch lists its attempts from oldest to newest. Its `preview_attempt` is the scheduling export's suggestion.

## E1. The account to use

For each attempt, take the highest-numbered signed revision in each ledger. A preview has no effect, even if its revision is higher. A signed correction replaces that role's earlier account in full. If either role lacks a signed account for the attempt, that attempt cannot support a filing.

## E2. What qualifies

A pair qualifies when **both** selected accounts independently establish all three facts about their own attempt.

1. Physical custody of every crate in the batch passed from packing to receiving by the end of the attempt. An approval, a signed checklist, a promise or the movement of packing material alone does not establish a transfer.
2. The crates crossed with their seals intact. Applying or replacing a seal afterward does not establish that it was intact at acceptance.
3. Receiving still held the complete batch when the attempt ended. A transfer reversed before the cutoff does not qualify.

Read the notes in context. A report may mention a proposal, steps within the same attempt, an earlier attempt, or filing the paperwork. Several deliveries within the same attempt may establish receipt of the complete batch if all crates crossed sealed and were held at close. An account about a different attempt cannot establish what happened in this one. A missing or unresolved fact leaves the pair unqualified.

Ledgers can also describe what happened to an empty trolley, packing material or the paperwork. These are separate from the return crates. When an account describes two items and refers to the first or second, follow which item moved and which item stayed.

| Example account | Meaning |
|---|---|
| Receiving took all the sealed cases from packing. They were still in receiving custody when the attempt closed. | Qualifies. |
| We signed the list here. The sealed crates stayed in the packing cage. | Paperwork only. |
| I received the first three sealed cases. Two were waiting at the packing bench at close. | The batch was incomplete. |
| All cases came across intact. I signed them back to packing before close. | Receiving gave up custody. |
| Packing brought the whole docket here. One crate crossed with its seal broken and we replaced it after receiving. | The seal was broken at handover. |
| Receiving accepted the full sealed case batch from packing. An empty cart went back to packing. The complete batch stayed here at close. | Qualifies. |

## E3. The controlling pair

Use the **latest qualifying attempt** and cite the two selected signed record IDs for that attempt. The pair is unordered. A batch with no qualifying attempt has no valid filing. The preview suggestion does not change the order or the eligible records.
