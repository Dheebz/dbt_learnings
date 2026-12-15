-- How revenue splits across payment methods. Was a Python model: a filter, a group by and a
-- share of total are plain SQL, and SQL keeps amount as DECIMAL.
with payments as (
    select * from {{ ref('stg_payments') }}
    where status = 'success'
),

by_method as (
    select
        payment_method,
        count(*) as number_of_payments,
        sum(amount) as total_amount
    from payments
    group by payment_method
),

final as (
    select
        payment_method,
        number_of_payments,
        total_amount,
        total_amount / sum(total_amount) over () as share_of_revenue
    from by_method
)

select * from final
