with orders as (
    select * from raw.orders
),

payments as (
    select * from raw.payments
),

successful_payments as (
    select order_id, amount_cents
    from payments
    where status = 'success'
),

final as (
    select
        lower(orders.status) as status,
        count(distinct orders.id) as orders,
        sum(successful_payments.amount_cents) / 100.0 as revenue
    from orders
    join successful_payments on successful_payments.order_id = orders.id
    group by 1
)

select * from final
order by revenue desc
