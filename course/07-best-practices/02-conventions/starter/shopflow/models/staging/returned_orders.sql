-- A quick model for the returns team. It works, but it breaks ShopFlow's conventions. Lesson 7.2.
select
    o.id as order_id,
    o.user_id as customer_id,
    c.email,
    o.order_date
from {{ source('shop', 'orders') }} as o
join {{ source('shop', 'customers') }} as c on c.id = o.user_id
where lower(o.status) = 'returned'
