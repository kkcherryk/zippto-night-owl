-- One row per real order (delivered or cancelled), enriched for analysis.
create or replace table int_orders as
select
  o.*,
  coalesce(r.refund_amount, 0)                        as refund_amount,
  r.order_id is not null                              as was_refunded,
  hour(o.created_at_ist)                              as hour_ist,
  hour(o.created_at_ist) < 4                          as is_night,
  case
    when hour(o.created_at_ist) < 4  then '1 Night (00-04)'
    when hour(o.created_at_ist) < 11 then '2 Morning (04-11)'
    when hour(o.created_at_ist) < 17 then '3 Afternoon (11-17)'
    when hour(o.created_at_ist) < 22 then '4 Evening (17-22)'
    else                                  '5 Late (22-24)'
  end                                                 as hour_band,
  cast(o.created_at_ist as date)                      as order_date,
  cast(date_trunc('week', o.created_at_ist) as date)  as week_start,
  date_diff('week', p.first_week_start, cast(date_trunc('week', o.created_at_ist) as date)) + 1 as week_no,
  cast(o.created_at_ist as date) >= p.launch_date     as is_post_launch,
  e.experiment_group,
  o.delivered_minutes <= o.promised_minutes           as on_time
from stg_orders o
left join stg_refunds r on r.order_id = o.order_id
left join stg_experiment e on e.customer_id = o.customer_id
cross join params p;
