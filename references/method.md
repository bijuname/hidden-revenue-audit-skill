# Method: what each number means

All numbers come from `scripts/analyse_orders.py`. This page explains them so the report describes them correctly.

## Cleaning

- Line-item exports (one row per product) are collapsed to one row per order: earliest date, highest value seen for that order (Shopify repeats the total only on the first line), and the set of products.
- Orders whose status mentions cancel, refund, void, return, RTO or fail are excluded and counted.
- Orders with no date, a zero or negative value, or no customer ID are excluded and counted. Guest orders without an ID can't be linked to a customer, so a high share weakens every repeat number.
- If the customer ID looks like an email or phone number, it is replaced with a random one-way code for this run only. Only the columns the analysis needs are read; the rest are ignored.
- `as_of` is the last order date unless the brand sets another.

## Repeat basics

- **Share of customers with 2+ orders:** customers with at least two orders ÷ all customers in the period. Customers who joined recently have had less time to come back, so this understates long-run repeat for a growing brand.
- **Share of revenue from repeat orders:** revenue from each customer's second and later orders ÷ all revenue.

## Second purchase

- **Within N days:** of customers whose first order was at least N days before `as_of` (so all had the full chance), the share who placed a second order within N days. Each window uses a different set of customers, so the rates for longer windows can be slightly lower than for shorter ones. Say so if it happens.
- **Days to second order (p25, median, p75, p90):** among customers who did order twice. The median is when half of second orders have happened. Send the second-order nudge a little before the median.

## Cohorts

- Customers are grouped by the month of their first order. Each cell is the share of that month's new customers who ordered again in a later calendar month (M1 = the month after). Cells for months not yet complete are left blank. Only the last 18 cohorts are shown.

## Segments (RFM)

- Recency is scored 1–5 by quintile of days since the last order (5 = most recent). Frequency is the order count, capped at 5. Monetary value is reported per segment but not used in the scoring, to keep segments easy to act on.
- Segments: Champions (R≥4, F≥4), Loyal (R≥3, F≥3), Potential loyalists (R≥4, F 2–3), New (R≥4, F=1), Promising (R=3, F=1), Need attention (R=3, F=2), Can't lose (R≤2, F≥4), At risk (R≤2, F 2–3), Hibernating (R=2, F=1), Lost (R=1, F=1).
- Quintiles depend on the brand's own data, so "recent" means recent for this brand.

## Hidden revenue pots

- **Lapse threshold:** the 90th percentile of all gaps between a customer's consecutive orders, with a floor of 90 days. Nine in ten repeat orders happen within this gap, so a customer past it is unlikely to return without a reason.
- **Second-purchase pot:** one-time buyers whose first order was between the median days-to-second-order and the lapse threshold ago. They are past the usual moment but still within reach.
- **Win-back pot:** customers with 2+ orders and none within the lapse threshold.
- **One-time buyers past the window:** one order, older than the lapse threshold. Least likely to return; test a single low-cost message before spending more.
- **Scenario values:** customers in the pot × an assumed extra share who place one more order × the brand's own average order value (second orders for the second-purchase pot, the lapsed customers' own orders for win-back). Second purchase uses +2, +5 and +10 percentage points; win-back uses 3%, 5% and 10%. These are illustrations of size, not forecasts. Only a holdout test shows the real effect.
- **Yearly value of lifting the second-purchase rate:** average new customers per month over the last six complete months × 12 × the extra percentage points × the average second-order value. This shows what a lasting improvement is worth as new customers keep arriving, rather than a one-off push to today's pot. Still a scenario, not a forecast.
- **Next product:** the most common pairs of first-order and second-order products or categories, and the first-order product of current one-time buyers.

## Limits to state in the report

- Only the channels in the export are covered. A customer who buys online and in store may look like a one-time buyer.
- Different IDs for the same person (two emails, a new phone number) split one customer into two and lower the repeat numbers.
- Seasonal brands (gifting, festive) will show bigger cohort swings; compare like-for-like months.
- Order value includes or excludes tax, discounts and shipping as exported; say which, from the brand's answer.
