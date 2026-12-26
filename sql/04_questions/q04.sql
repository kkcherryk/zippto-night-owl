-- Q4. Average order value (GMV) of night and day orders since launch.
select
  case when is_night then 'night' else 'day' end as period,
  count(*)                                       as orders,
  round(avg(gmv), 2)                             as aov
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
