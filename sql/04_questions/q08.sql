-- Q8. Of customers with at least one delivered night order since launch, the % with two or more.
with per_customer as (
  select customer_id, count(*) as night_orders
  from int_orders
  where status = 'DELIVERED' and is_post_launch and is_night
  group by customer_id
)
select
  count(*)                                                                as night_customers,
  count(*) filter (where night_orders >= 2)                               as repeat_customers,
  round(100.0 * count(*) filter (where night_orders >= 2) / count(*), 2)  as night_repeat_rate_pct
from per_customer;
