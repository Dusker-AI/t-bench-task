# Northgate Telecom: Wholesale Voice Interconnect Agreement, standard terms (2024 edition)

| | |
|---|---|
| Terms | NGT-WVIA-2024 |
| Used for | Every wholesale voice interconnect agreement Northgate has signed since 2024-01-01, and every earlier agreement, conformed to these terms on 2024-01-01 |
| Amended by | Amendments 1 and 2 (this folder) |
| Customer's schedule | The customer's invoice currency and contacts (`customer.json` of each billing period), and the customer's rate deck and rate notifications |

This copy shows the rating, invoicing and dispute terms. The service, capacity, quality, liability and term clauses are omitted.

---

## 1. Definitions

1.1 **Call**: an answered call that the Customer delivers to Northgate for termination. Each Call has one call detail record (**CDR**) from Northgate's switches.

1.2 **Dialled number**: the number to which the Customer delivers the Call, in international form.

1.3 **Rate deck**: the list of destination codes that Northgate issues to the Customer. For each code it states the destination, the destination class (`FIXED`, `MOBILE`, `PREMIUM` or `SATELLITE`), the destination's country, a peak and an off-peak rate per minute in US dollars, and the date from which those rates apply.

1.4 **Rate notification**: Northgate's written notice to the Customer of new rates for one or more codes of the rate deck.

1.5 **Billing month**: a calendar month in UTC.

1.6 **Time band**: peak or off-peak, as set out in Northgate's Time Bands and Billing Calendar.

## 2. Services

(Omitted.)

## 3. Rates

3.1 Each Call is charged at the rate per minute that the Customer's rate deck, as amended by rate notifications, gives for the destination of the Dialled number, in the Call's time band, on the day the Call starts.

3.2 A rate applies from 00:00:00 UTC on its effective date, to Calls that start on or after that time.

3.3 A rate notification amends only the codes it lists. Every other code keeps its rate, including the other codes of the same destination.

3.4 **Notice.** A new rate that is higher than the rate it replaces (an increase) takes effect no earlier than seven days after the date of the rate notification. If the notification states an earlier effective date for an increase, the increase takes effect on the seventh day after the notification date: a notification dated 2 March can raise a rate from 9 March, not before. Any other new rate takes effect on the date the notification states. The peak and the off-peak rate of a code are compared separately.

## 4. Billing increments and minimum charge

4.1 A Call is billed by its duration, rounded up in billing increments set by the destination class of the code at which the Call is rated. An increment of a/b means a first increment of a seconds followed by increments of b seconds.

| Destination class | Billing increment |
|---|---|
| `FIXED` | 60/60 |
| `MOBILE` | 30/6 |
| `PREMIUM` | 1/1 |
| `SATELLITE` | 60/60 |

4.2 The charge for a Call is its billed duration in minutes × the rate per minute, and at least the minimum charge per Call of USD 0.0050.

## 5. Surcharges

5.1 In addition to the rates, Northgate charges the surcharges in its Surcharge Schedule, as amended from time to time. An amendment of the Surcharge Schedule applies from the date it states.

## 6. Invoicing and payment

6.1 Northgate invoices each billing month within five business days of the end of the month.

6.2 Northgate invoices in the Customer's invoice currency (US dollars, euros or pounds sterling), as stated in the Customer's schedule. Northgate's FX Policy sets how US dollar rates and charges are converted into euros or pounds sterling.

6.3 Payment is due 30 days after the invoice date.

## 7. Disputes

7.1 The Customer may dispute an invoice in writing within 30 days of the invoice date, stating the Calls and the amounts it disputes.

7.2 An invoice, or any part of an invoice, that is not disputed within that period is final and binding on both parties.

7.3 A dispute is resolved under these terms, the Customer's rate deck and rate notifications, and the documents they refer to.
