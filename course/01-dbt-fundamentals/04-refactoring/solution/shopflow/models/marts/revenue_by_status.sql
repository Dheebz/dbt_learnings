with orders as (
    select * from {{ ref('stg_orders') }}
),

payments as (
    select * from {{ ref('stg_payments') }}
),

successful_payments as (
    select order_id, amount
    from payments
    where status = 'success'
),

final as (
    select
        orders.status,
        count(distinct orders.order_id) as orders,
        sum(successful_payments.amount) as revenue
    from orders
    join successful_payments on successful_payments.order_id = orders.order_id
    group by 1
)

select * from final
order by revenue desc
