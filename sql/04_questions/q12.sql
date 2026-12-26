-- Q12. Delivered night orders per ASSIGNED user since launch, and the lift.
with per_group as (
  select e.experiment_group,
         count(distinct e.customer_id) as assigned_users,
         count(o.order_id)             as night_orders
  from stg_experiment e
  left join int_orders o
    on o.customer_id = e.customer_id and o.status = 'DELIVERED' and o.is_post_launch and o.is_night
  group by e.experiment_group
)
select
  experiment_group, assigned_users, night_orders,
  round(night_orders / assigned_users, 4) as night_orders_per_user,
  round(100.0 * ((night_orders / assigned_users)
        / max(case when experiment_group = 'control' then night_orders / assigned_users end) over () - 1), 2) as lift_pct
from per_group
order by experiment_group;
