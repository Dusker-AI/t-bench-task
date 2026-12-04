# DutyCalc 5: configuration guide, Kestrel Home Goods

| | |
|---|---|
| Vendor | Northgate Trade Software |
| Product | DutyCalc 5 duty and fee engine |
| Customer profile | KESTREL-HG |
| Document revision | 2024-10-07 (FY2025 fee table loaded) |

This guide describes how DutyCalc 5 computes duties and fees for Kestrel's broker exports. It was written for go-live in 2021 and last revised when the FY2025 fee table was loaded.

---

## 1. Reading broker exports

1.1 DutyCalc 5 reads each row of `entries.csv` and each row of `lines.csv` in a broker export.

1.2 A line's HTS number, country of origin and special program indicator (SPI) are read as filed.

1.3 DutyCalc 5 reads every Chapter 99 heading listed on a line. Headings are separated by semicolons; spaces around them are ignored.

1.4 Quantities are read to one decimal place, in the HTS unit of quantity. The unit written after the number is not checked.

1.5 Invoice values and metal content values are converted to US dollars at the certified rate for the date of entry, and rounded to whole dollars. If no rate was certified that day, the last earlier rate is used.

## 2. Duties

2.1 Regular duty is charged at the HTS general rate: an ad valorem rate on the entered value, a specific rate on the quantity, and both parts of a compound rate. A line that claims USMCA (SPI `S`) has no regular duty.

2.2 Section 301 and Section 232 duties are charged for the Chapter 99 headings on a line, at the rates in DutyCalc 5's tariff data, whether or not a special program is claimed. An exclusion heading cancels the line's Section 301 duty while the exclusion is in effect.

2.3 Section 232 duty for a derivative heading is charged on the reported metal content value, or on the entered value if none is reported.

2.4 Each duty is computed for the line as a whole: a compound rate gives one regular duty amount.

## 3. Fees

3.1 Merchandise processing fee (MPF): 0.3464% of the entered value of an entry's lines, except lines that claim USMCA. Minimum $32.71 and maximum $634.62 per entry (FY2025 fee table).

3.2 The MPF is computed on the entry's total entered value and rounded to the cent. The minimum and maximum then apply.

3.3 Each line's MPF is its share of the entry's MPF in proportion to entered value. Any rounding difference goes to the line with the largest entered value.

3.4 Harbor maintenance fee (HMF): 0.125% of the entered value of each line of a vessel entry (modes 10 and 11), rounded per line. The entry's HMF is the sum of its lines.

## 4. Amounts

4.1 Every computed amount is rounded to the cent half to even (banker's rounding).

4.2 DutyCalc 5 writes one row per line and code with a non-zero amount (`DUTY`, `S301`, `S232`, `MPF`, `HMF`), and one row per entry and fee (`MPF`, `HMF`) with `line_no` left empty.
