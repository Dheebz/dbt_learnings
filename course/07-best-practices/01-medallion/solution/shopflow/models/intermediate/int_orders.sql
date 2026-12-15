-- One row per order, with what was paid for it. The building block for every mart that
-- needs "orders and their money", so the payment logic lives in one place.
with orders as (
    select * from {{ ref('stg_orders') }}
),

payments as (
    select * from {{ ref('stg_payments') }}
),

order_payments as (
    select
        order_id,
        count(*) as number_of_payment_attempts,
        sum(amount) filter (where status = 'success') as amount_paid
    from payments
    group by order_id
),

final as (
    select
        orders.order_id,
        orders.customer_id,
        orders.order_date,
        orders.status,
        coalesce(order_payments.number_of_payment_attempts, 0) as number_of_payment_attempts,
        coalesce(order_payments.amount_paid, 0) as amount_paid,
        order_payments.amount_paid is not null as is_paid
    from orders
    left join order_payments on order_payments.order_id = orders.order_id
)

select * from final
