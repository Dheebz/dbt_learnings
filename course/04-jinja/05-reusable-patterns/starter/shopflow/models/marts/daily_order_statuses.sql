-- One row per day: how many orders were placed that day, by status.
-- TODO: one <status>_orders column per status in var('order_statuses'), using pivot_sum.
with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    order_date,
    count(*) as total_orders
from orders
group by order_date
