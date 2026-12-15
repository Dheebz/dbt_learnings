-- One row per paid order: how much was paid with each payment method.
-- Successful payments only.
{% set payment_methods = ['card', 'paypal', 'gift_card', 'bank_transfer'] %}

with payments as (
    select * from {{ ref('stg_payments') }}
    where status = 'success'
),

pivoted as (
    select
        order_id,
        {% for method in payment_methods %}
        sum(case when payment_method = '{{ method }}' then amount else 0 end) as {{ method }}_amount,
        {% endfor %}
        sum(amount) as total_amount
    from payments
    group by order_id
),

final as (
    select
        *,
        -- the method that paid the most for this order
        case
            {% for method in payment_methods %}
            when {{ method }}_amount = greatest(
                {%- for m in payment_methods %}{{ m }}_amount{% if not loop.last %}, {% endif %}{% endfor -%}
            ) then '{{ method }}'
            {% endfor %}
        end as main_payment_method
    from pivoted
)

select * from final
