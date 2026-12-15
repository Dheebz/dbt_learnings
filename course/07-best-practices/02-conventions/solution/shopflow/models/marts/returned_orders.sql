-- Returned orders, with who to contact: for the returns team.
with orders as (
    select * from {{ ref('int_orders') }}
    where status = 'returned'
),

customers as (
    select * from {{ ref('stg_customers') }}
),

final as (
    select
        orders.order_id,
        orders.customer_id,
        customers.email,
        orders.order_date,
        orders.amount_paid
    from orders
    join customers on customers.customer_id = orders.customer_id
)

select * from final
