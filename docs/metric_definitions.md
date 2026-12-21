# Metric definitions

One definition per metric, used by the SQL, the dashboard and the report.

| Metric | Definition |
|---|---|
| **Night** | Order placed 00:00–03:59 IST. Night delivery launched 28 Sep 2026; there are no night orders before that. |
| **Hour bands** | Night 00–04 · Morning 04–11 · Afternoon 11–17 · Evening 17–22 · Late 22–24 (IST). No orders exist 04–06. |
| **Week** | Monday-start week. `week_no` 1 = week of 3 Aug; week 9 = launch week (28 Sep). |
| **Order** | A real order after cleaning: test rows removed, duplicates removed, refund rows split off. Includes cancelled. |
| **Delivered order** | Order with status DELIVERED (refunded orders were delivered first, so they count). Used for all money metrics. |
| **GMV** | Basket value before discount, as recorded on the order. |
| **Net goods value** | GMV − discount − refund attributed to that order. |
| **Goods margin** | 22% × net goods value (cost sheet). |
| **Net revenue** | Goods margin + delivery fee. |
| **Contribution before store cost** | Net revenue − rider cost for the order's IST hour − ₹7 packaging. |
| **Night store cost share** | ₹2,300 ÷ delivered night orders at that store that night. Day orders: 0. |
| **Contribution margin (margin)** | Contribution before store cost − night store cost share. |
| **Store-night profit** | Sum of contribution before store cost for that store-night − ₹2,300. |
| **Break-even orders per store-night** | ₹2,300 ÷ average contribution before store cost per night order. |
| **AOV** | Average GMV per delivered order. |
| **Repeat rate** | Share of customers with at least one delivered order in the selection who have 2 or more. |
| **On-time %** | Share of delivered orders with delivered_minutes ≤ promised_minutes (10 day, 15 night). |
| **Night conversion** (experiment) | Share of *assigned* customers with ≥ 1 delivered night order in the 8 post-launch weeks. |
| **Per-user metrics** (experiment) | Totals over the 8 post-launch weeks ÷ all assigned customers (zeros included). |
