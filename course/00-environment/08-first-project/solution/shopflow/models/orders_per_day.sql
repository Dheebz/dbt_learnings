select
    order_date,
    count(*) as number_of_orders
from raw.orders
group by order_date
