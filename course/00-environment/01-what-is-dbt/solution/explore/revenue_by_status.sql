select
    lower(o.status) as status,
    count(distinct o.id) as orders,
    sum(p.amount_cents) / 100.0 as revenue
from raw.orders as o
join raw.payments as p on p.order_id = o.id
where p.status = 'success'
group by 1
order by revenue desc
