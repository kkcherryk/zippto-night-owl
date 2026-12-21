-- Load raw files exactly as delivered. Everything is read as text first so nothing
-- is silently coerced before we have looked at it.
create or replace table raw_orders as
select * from read_csv('data/raw/orders.csv', header = true, all_varchar = true);

create or replace table raw_customers as
select * from read_csv('data/raw/customers.csv', header = true, all_varchar = true);

create or replace table raw_experiment as
select * from read_csv('data/raw/experiment_assignment.csv', header = true, all_varchar = true);

create or replace table raw_stores as
select * from read_csv('data/raw/stores.csv', header = true, all_varchar = true);

create or replace table raw_riders as
select * from read_csv('data/raw/riders.csv', header = true, all_varchar = true);

create or replace table raw_rider_cost as
select cast(hour as int) as hour, cast(rider_cost_per_order as double) as rider_cost_per_order
from read_csv('data/raw/cost_rider_by_hour.csv', header = true, all_varchar = true);

create or replace table raw_cost_sheet as
select * from read_json('data/raw/cost_sheet.json');
