-- Every order that has moved past 'placed' must be paid in full:
-- its successful payments add up to the value of its items.
-- A test passes when it returns no rows, so: return the orders where that isn't true.
with items as (
    select
        order_id,
        sum(quantity * unit_price) as items_total
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select
        order_id,
        sum(amount) as paid_total
    from {{ ref('stg_payments') }}
    where status = 'success'
    group by order_id
)

select
    orders.order_id,
    orders.status,
    coalesce(items.items_total, 0) as items_total,
    coalesce(payments.paid_total, 0) as paid_total
from {{ ref('stg_orders') }} as orders
left join items on items.order_id = orders.order_id
left join payments on payments.order_id = orders.order_id
where orders.status <> 'placed'
  -- compare money with a tolerance: these amounts are floats until a mart casts them
  and abs(coalesce(items.items_total, 0) - coalesce(payments.paid_total, 0)) >= 0.01
