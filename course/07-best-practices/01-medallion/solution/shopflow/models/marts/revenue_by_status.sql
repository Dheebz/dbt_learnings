with orders as (
    select * from {{ ref('int_orders') }}
),

final as (
    select
        status,
        count(*) as orders,
        sum(amount_paid) as revenue
    from orders
    where is_paid
    group by status
)

select * from final
order by revenue desc
