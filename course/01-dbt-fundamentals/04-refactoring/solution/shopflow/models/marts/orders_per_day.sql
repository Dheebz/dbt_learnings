with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    order_date,
    count(*) as number_of_orders
from orders
group by order_date
