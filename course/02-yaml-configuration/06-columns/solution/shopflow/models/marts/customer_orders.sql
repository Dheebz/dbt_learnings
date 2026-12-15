with customers as (
    select * from {{ ref('stg_customers') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
),

payments as (
    select * from {{ ref('stg_payments') }}
),

order_summary as (
    select
        customer_id,
        min(order_date) as first_order_date,
        max(order_date) as most_recent_order_date,
        count(*) as number_of_orders
    from orders
    group by customer_id
),

customer_payments as (
    select
        orders.customer_id,
        sum(payments.amount) as lifetime_value
    from payments
    join orders on orders.order_id = payments.order_id
    where payments.status = 'success'
    group by orders.customer_id
),

final as (
    select
        customers.customer_id,
        customers.first_name,
        customers.last_name,
        customers.email,
        order_summary.first_order_date,
        order_summary.most_recent_order_date,
        coalesce(order_summary.number_of_orders, 0) as number_of_orders,
        -- decimal, not double: money must not pick up floating-point error
        cast(coalesce(customer_payments.lifetime_value, 0) as decimal(12, 2)) as lifetime_value
    from customers
    left join order_summary on order_summary.customer_id = customers.customer_id
    left join customer_payments on customer_payments.customer_id = customers.customer_id
)

select * from final
