# Aircheck guide

## A1. Controlling report

Each incident in the traffic export describes repeated bookings using the same affected read and transmission arrangement. Its `ledger_missed` flag is provisional. Select the highest-numbered signed record in `airchecks.jsonl` for the incident. Ignore draft records. Revisions are unique per incident. The file order has no authority.

Each record has string `id` and `incident`, an integer `revision`, a `status` of `signed` or `draft`, and a plain-English `note`. The signed note describes the result for the bookings listed against that incident.

## A2. Whether a replacement is due

A replacement is due for an original read that was absent, truncated or replaced by the wrong material on the **audience return**. The booked opening, middle and closing line must all have reached the audience without an interruption for a read to count as complete.

The audience return is what the public heard. The audition, cue monitor and proposed console changes describe preparation. Use the actual effects of the changes and their timing relative to the booked words. A cut away after the closing line leaves a read complete if its opening and middle also went out. A switch onto the read after its opening loses the beginning even when listeners hear the closing line.

An absent signed report or an unresolved audience outcome does not authorize a replacement.

| Signed report example | Replacement due |
|---|---|
| The audience return carried the full booked read from opening through closing. | No |
| The audience return dropped the closing line of the booked read. | Yes |
| The audition stopped early. The audience return played the complete booked read. | No |
| The studio heard the complete read. The audience return played the station announcement instead. | Yes |

## A3. Evidence to cite

Every eligible replacement cites the single controlling signed record ID. One confirmed outcome applies to all spots listed against its incident.
