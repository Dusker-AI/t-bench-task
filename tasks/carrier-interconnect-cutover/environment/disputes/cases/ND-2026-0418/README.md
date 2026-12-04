# Billing period directory: field dictionary

A billing period directory holds one customer's calls for one billing month, with the customer's schedule, its rate
deck and the rate notifications Northgate has sent it.

| File | Contents |
|---|---|
| `period.json` | `period_id`, `customer_id`, `billing_month` (`YYYY-MM`), `period_start`, `period_end`, `invoice_date`, and `cdr_files`: the period's CDR files (paths relative to the directory) |
| `customer.json` | the customer's schedule under the Interconnect Agreement: `customer_id`, `name`, `country`, `agreement`, `terms`, `signed_date`, `invoice_currency` (`USD`, `EUR` or `GBP`), `payment_terms_days`, `billing_contact` |
| `deck.csv` | the customer's rate deck as last issued, one row per destination code: `prefix` (the code: leading digits of the international number, without `+` or an international prefix), `destination`, `country` (ISO 3166 code of the destination's country; `XS` for satellite networks), `class` (`FIXED`, `MOBILE`, `PREMIUM` or `SATELLITE`), `rate_peak` and `rate_offpeak` (US dollars per minute), `effective_date` (the date the code's current rates took effect) |
| `notifications.csv` | the rate notifications Northgate has sent the customer since the deck was issued, one row per code: `notification_id`, `notified_date`, `prefix`, `destination`, `rate_peak` and `rate_offpeak` (the new rates, US dollars per minute), `effective_date` (the date the notification states) |
| `cdrs/*.csv` | call detail records from Northgate's switches, one row per answered call: `call_id`, `a_number` (the calling number as received; blank, `anonymous` or zeros when the caller's number is withheld), `b_number` (the dialled number as the customer's switch sent it: the international number, with a leading `+`, `00` or `011`, or with none), `start_time` (answer time, UTC, ISO 8601), `duration` (seconds), `trunk` (the customer's trunk group), `origin_country` (ISO 3166 code of the country where the call originated, as the customer's switch reports it; blank when not reported) |

- Deck and notification rates are in US dollars per minute.
- A billing month runs from 00:00:00 UTC on its first day to 23:59:59 UTC on its last day. Every call in the CDR files
  started in the billing month.
