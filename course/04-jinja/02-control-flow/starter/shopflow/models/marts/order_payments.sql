-- One row per paid order: how much was paid with each payment method.
-- Successful payments only. Methods: card, paypal, gift_card, bank_transfer.
--
-- Writing four nearly identical sum(case ...) lines by hand is exactly what Jinja is for.
-- TODO: replace the hand-written column with a Jinja for loop over payment_methods.
{% set payment_methods = ['card', 'paypal', 'gift_card', 'bank_transfer'] %}

with payments as (
    select * from {{ ref('stg_payments') }}
    where status = 'success'
),

pivoted as (
    select
        order_id,
        sum(case when payment_method = 'card' then amount else 0 end) as card_amount,
        sum(amount) as total_amount
    from payments
    group by order_id
)

select * from pivoted
