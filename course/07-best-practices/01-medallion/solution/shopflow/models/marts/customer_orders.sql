with customers as (
    select * from {{ ref('stg_customers') }}
),

orders as (
    select * from {{ ref('int_orders') }}
),

customer_summary as (
    select
        customer_id,
        min(order_date) as first_order_date,
        max(order_date) as most_recent_order_date,
        count(*) as number_of_orders,
        sum(amount_paid) as lifetime_value
    from orders
    group by customer_id
),

final as (
    select
        customers.customer_id,
        customers.first_name,
        customers.last_name,
        customers.email,
        customer_summary.first_order_date,
        customer_summary.most_recent_order_date,
        coalesce(customer_summary.number_of_orders, 0) as number_of_orders,
        -- decimal, not double: money must not pick up floating-point error
        cast(coalesce(customer_summary.lifetime_value, 0) as decimal(12, 2)) as lifetime_value
    from customers
    left join customer_summary on customer_summary.customer_id = customers.customer_id
)

select * from final
