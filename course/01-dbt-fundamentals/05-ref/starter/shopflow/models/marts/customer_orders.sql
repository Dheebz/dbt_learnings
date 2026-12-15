-- One row per customer, with their order history and lifetime value.
-- Columns: customer_id, first_name, last_name, email,
--          first_order_date, most_recent_order_date, number_of_orders, lifetime_value
with customers as (
    select * from {{ ref('stg_customers') }}
),

-- import orders and payments the same way

final as (
    select
        customers.customer_id,
        customers.first_name,
        customers.last_name,
        customers.email
    from customers
)

select * from final
