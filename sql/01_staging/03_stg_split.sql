-- Issue 5: refunds arrive as separate negative rows "<order_id>-R", stamped 6 h after
-- the original. We attach each refund to its original order so the refund lands in the
-- hour band / night of the original order, not 6 hours later.
create or replace table stg_refunds as
select
  replace(order_id, '-R', '')  as order_id,
  -gmv                         as refund_amount,   -- stored positive
  created_at_ist               as refunded_at_ist
from stg_orders_dedup
where is_refund_row;

create or replace table stg_orders as
select * exclude (is_refund_row, is_test)
from stg_orders_dedup
where not is_refund_row;

create or replace table stg_customers as
select customer_id, city, cast(signup_date as date) as signup_date from raw_customers;

create or replace table stg_experiment as
select customer_id, experiment_group, cast(assigned_at as date) as assigned_at from raw_experiment;

create or replace table stg_stores as
select store_id, city, lower(night_enabled) = 'true' as night_enabled from raw_stores;

create or replace table stg_riders as select rider_id, city from raw_riders;
