-- One row per product: how much of it has sold, excluding cancelled orders.
with products as (
    select * from {{ ref('stg_products') }}
),

order_items as (
    select * from {{ ref('stg_order_items') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
),

sales as (
    select
        order_items.product_id,
        sum(order_items.quantity) as units_sold,
        count(distinct order_items.order_id) as number_of_orders,
        sum(order_items.quantity * order_items.unit_price) as gross_revenue
    from order_items
    join orders on orders.order_id = order_items.order_id
    where orders.status <> 'cancelled'
    group by order_items.product_id
),

final as (
    select
        products.product_id,
        products.product_name,
        products.category,
        coalesce(sales.units_sold, 0) as units_sold,
        coalesce(sales.number_of_orders, 0) as number_of_orders,
        coalesce(sales.gross_revenue, 0) as gross_revenue
    from products
    left join sales on sales.product_id = products.product_id
)

select * from final
