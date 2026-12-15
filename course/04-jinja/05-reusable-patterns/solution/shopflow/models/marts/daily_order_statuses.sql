-- One row per day: how many orders were placed that day, by status.
with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    order_date,
    {{ pivot_sum('status', var('order_statuses'), suffix='_orders') }},
    count(*) as total_orders
from orders
group by order_date
