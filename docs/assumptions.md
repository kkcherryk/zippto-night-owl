# Assumptions and judgement calls

1. **Refunds** reduce net goods value of the original order (and therefore goods margin). Delivery fee is kept. Rider and packaging costs were already incurred.
2. **Cancelled orders** earn nothing and cost nothing (no rider trip, no packaging). They stay in `int_orders` for cancellation rates.
3. **Night store cost** is spread over *delivered* night orders in that store-night. Every one of the 896 store-nights had orders, so the total store cost is fully allocated.
4. **Duplicates:** when an order appears in both systems, the app copy is kept. Both copies are identical after cleaning (tested).
5. **Experiment** is analysed intent-to-treat at customer level. The primary metric (total contribution per customer before store cost) excludes store cost because it is fixed per store-night and doesn't depend on the group.
6. **Scenarios** (closing hour, cities, fee) assume customers don't shift orders to other hours, and that demand responds linearly to the fee between ₹0 and ₹25. Whether the ₹2,300 store cost is hourly or fixed is unknown, so both are shown.
7. **Annualised figures** are 8-week figures × 6.5 and ignore seasonality.
