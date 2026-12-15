-- The ten highest-lifetime-value customers in one country (var focus_country, default GB),
-- with what they paid through each payment method that actually occurs in the data.
{# Previous version, kept for reference: select * from ref('top_customers_v1') limit 10 #}
{%- set methods = column_values(ref('stg_payments'), 'payment_method') %}

with customers as (
    select * from {{ ref('customer_orders') }}
),

countries as (
    select customer_id, country_code from {{ ref('stg_customers') }}
),

customer_payments as (
    select
        orders.customer_id,
        payments.payment_method,
        payments.amount
    from {{ ref('stg_payments') }} as payments
    join {{ ref('stg_orders') }} as orders on orders.order_id = payments.order_id
    where payments.status = 'success'
),

by_method as (
    select
        customer_id,
        {{ pivot_sum('payment_method', methods, then_value='amount', suffix='_amount') }}
    from customer_payments
    group by customer_id
),

final as (
    select
        customers.customer_id,
        customers.first_name,
        customers.last_name,
        countries.country_code,
        customers.lifetime_value,
        {%- for method in methods %}
        coalesce(by_method.{{ method }}_amount, 0) as {{ method }}_amount,
        {%- endfor %}
        customers.number_of_orders
    from customers
    join countries on countries.customer_id = customers.customer_id
    left join by_method on by_method.customer_id = customers.customer_id
    where countries.country_code = '{{ var('focus_country', 'GB') }}'
    order by customers.lifetime_value desc
    limit 10
)

select * from final
