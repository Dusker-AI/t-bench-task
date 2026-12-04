# Approval guide

## A1. Which message controls

The intake suggestion is the booking team's proposal. An exchange requires consent from the rehearsal booking holder. Each signed record is a message from that holder. For a booking, use the highest signed revision in `acceptances.jsonl`. Drafts, superseded signed revisions and file order confer no authority.

Each record has string `id` and `booking`, integer `revision`, `status` of `signed` or `draft`, and plain-English `note`. Revision numbers are unique within the booking. Without a controlling message that approves a destination for the rehearsal, keep the booking where it is.

## A2. Which destinations were approved

An approval must be for this rehearsal and for the destination being used. A proposal, an enquiry about availability, or an agreement for a separate activity such as a soundcheck does not authorize a rehearsal exchange. A message may approve several alternatives and may narrow an approval with a condition or exception.

Quoted session labels refer to the `label` in the timetable for the booking's program. Compare start minutes for earlier or later and use the slot's scheduled duration and piano field for room conditions. An unqualified approval of any listed alternative covers all of that booking's listed alternatives. Evaluate each approval with its own qualifiers against the timetable. The desk checks availability when applying the move.

| Signed message example | Approved destinations |
|---|---|
| I approve moving this rehearsal to any listed alternative. | All listed alternatives |
| I approve "Maple" for this rehearsal. "Pine" was only an enquiry. | Maple, if listed for the booking |
| The technician suggested "Maple". I have not approved a move. | None |
| I approve "Pine" for this rehearsal if it has a piano. | Pine, if listed and its timetable entry has a piano |

## A3. Evidence to cite

Every move cites the exact `id` of the controlling signed record that approves that destination. The starter accepts a mapping from booking ID to a mapping of approved alternative slot IDs to that proof ID.
