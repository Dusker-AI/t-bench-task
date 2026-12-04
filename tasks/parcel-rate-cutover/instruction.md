Meridian Outfitters audits every Continental Parcel Service (CPS) invoice against the charges it expects. Since 2025 those expected charges have come from ShipRate 6, a vendor rating engine. Meridian is retiring ShipRate 6.

Build the replacement rater in `/app/rater`, a Python package. It must apply Meridian's parcel rating policy MRP-2026. Wherever the policy leaves a calculation to the rating system, it must give exactly the result ShipRate 6 gives.

- `/app/policy/`: MRP-2026
- `/app/tariff/`: the CPS Service Guide 2026
- `/app/contract/`: Meridian's pricing agreement with CPS (Amendment 3, and the Amendment 2 it replaced)
- `/app/bulletins/`: CPS bulletins
- `/app/docs/`: the vendor's configuration guide for ShipRate 6
- `/app/disputes/`: invoice audit disputes resolved recently, with each package's batch data
- `/app/data/`: this week's batch from the Reno distribution centre (`README.md` there describes the files)
- ShipRate 6 itself runs as a test service at `$SHIPRATE_URL` (`GET /` there explains its use). It returns its own charges for any batch directory you send it. Its source code is not available.

Requirements:

- Transportation Finance runs the rater as `cd /app && python3 -m rater --batch <batch directory> --out <charges.csv>`, once for each distribution centre's batch. Each directory has the same layout as `/app/data`.
- The output is a CSV with the header `shipment_id,package_no,charge_code,amount` and one line per package and charge code with a non-zero amount (MRP-2026 section 2). `amount` has two decimals.
- The rater must run on the Python 3.12 standard library and pandas 2.2.3, without network access, in under 60 seconds per batch.

Only the contents of `/app/rater` are kept when you finish.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
