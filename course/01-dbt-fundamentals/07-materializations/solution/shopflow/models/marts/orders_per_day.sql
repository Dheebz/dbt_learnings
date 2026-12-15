-- Tiny and cheap to compute, and should always reflect the latest orders: keep it a view.
{{ config(materialized='view') }}

with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    order_date,
    count(*) as number_of_orders
from orders
group by order_date
