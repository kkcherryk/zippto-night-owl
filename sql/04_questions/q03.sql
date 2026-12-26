-- Q3. Night share of delivered orders since launch.
select
  count(*) filter (where is_night)                               as night_orders,
  count(*)                                                       as all_orders,
  round(100.0 * count(*) filter (where is_night) / count(*), 2)  as night_share_pct
from int_orders
where status = 'DELIVERED' and is_post_launch;
