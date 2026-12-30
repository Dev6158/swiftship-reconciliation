# SwiftShip Recon: Handover Memo

**To:** VP of Operations, SwiftShip  
**From:** Dev  
**Date:** 30 December 2026

## The bottom line

SwiftShip Recon compares your orders, carrier tracking and carrier bills, and flags where money may be leaking. In the sample data it found **$8,540.52 of exposure**, with no dollar counted twice. The largest part is **$5,737.03 in carrier overcharges** that you can dispute.

| Where the money is | Amount |
|---|---|
| Carrier overcharges (biggest leak; recoverable if disputes succeed) | $5,737.03 |
| Bills that match no order (hold and check) | $1,355.50 |
| Potential late-delivery (SLA) penalties | $1,143.68 |
| Customer refund claims | $304.31 |
| **Total exposure** | **$8,540.52** |

**Monthly opportunity:** the sample covers about 10 days of orders. If your real volume and error rates look like it, total exposure would be roughly **$23,000–26,000 a month**. This is an illustration, not a forecast or a promise of savings.

**Please note:** the data is synthetic. The exchange rates, the 2% billing tolerance and the Enterprise/Standard late-delivery penalty schedule are **our assumptions**, not SwiftShip or AntBox contract terms.

## Top 3 fixes

1. **Check carrier bills before paying them** ($5,737.03, 12 bills). Catch overcharges, duplicates and charges on cancelled orders.
2. **Hold any bill without a matching order** ($1,355.50, 2 bills). Pay only after someone confirms what it is for.
3. **Act on late and stuck shipments early** ($1,143.68, 12 late orders). Escalate Enterprise customers first.

## What works today (Day 1)

- A dashboard of exceptions and their dollar impact.
- Matching of orders, tracking and bills.
- A quarantine list for records that are faulty, so nothing is silently dropped.
- Plain explanations of causes, plus draft emails that a person reviews and sends.
- A simulator to show how the system handles bad data.

Anyone with access to the app can view the dashboards. Running the simulator, resetting it and correcting quarantined records are locked until an administrator password (`SWIFTSHIP_ADMIN_TOKEN`) is set up and entered. All 41 automated tests passed.

**Not included yet:** the app runs on sample data. You cannot upload your own files from the screen, and it has no live connection to your systems or carriers.

## Next 30 days (weeks 2–4, needs your IT and ERP teams)

- **Week 2:** share real contract rates and penalty terms, and arrange access to ERP, carrier and billing data.
- **Week 3:** connect those feeds and move to a permanent, backed-up database.
- **Week 4:** add company logins with user roles, and automated ticketing and email. Compare results with a sample checked by hand.

## Runbook

### A. A carrier tracking feed goes down

This applies once live feeds are connected. The current version does not raise an outage alert.

1. Note the carrier and the time of its last update.
2. Tell IT and ask the carrier when service will return.
3. Treat that carrier's "stuck" and "late" flags as unconfirmed. Do not send complaints or accept penalties based on them.
4. Check urgent and Enterprise shipments directly with the carrier.
5. When the feed returns, ask IT to load the missed updates, then review the flags again.

### B. Quarantined records pile up

1. Open **Quarantine** in the side menu and filter by source and status.
2. Look for a shared cause, such as one carrier or one missing field, and report it to whoever supplies that data.
3. Start with records that affect the most money or Enterprise customers.
4. Select a record and read why it was held.
5. If you know the correct value, fix it and choose **Validate & Reprocess** (administrator only). Never guess.
6. If it should not be used, choose **Mark as Rejected** and record why. Exact duplicates cannot be reprocessed.

## 30-day measures of success

These are proposed targets, to be agreed with you. Start measuring once real data is connected.

| Measure | Starting point (sample) | 30-day target |
|---|---|---|
| Overcharge dollars disputed | $5,737.03 found | At least 90% disputed |
| Overcharge dollars recovered or credited | None yet | At least 50% of disputed |
| Late-delivery rate | 20.7% (12 of 58 orders) | Down by a quarter from your first real week |
| Unmatched bills | 2 ($1,355.50) | All reviewed within 2 business days; none paid unchecked |
| Quarantine backlog | 15 records | Average age under 2 business days |
