-- One row per successful payment. Payments only ever arrive, so rebuilding the whole table on every
-- run is wasted work: process only what's new.
{{
    config(
        materialized='incremental',
        unique_key='payment_id',
        incremental_strategy='delete+insert',
        on_schema_change='append_new_columns'
    )
}}

with payments as (
    select * from {{ ref('stg_payments') }}
    where status = 'success'

    {% if is_incremental() %}
    -- Only payments newer than the newest we already have, less 3 days for late arrivals.
    -- unique_key replaces any of those we've seen before, so nothing is duplicated.
    and created_at >= (select max(created_at) - interval 3 day from {{ this }})
    {% endif %}
),

orders as (
    select order_id, customer_id from {{ ref('int_orders') }}
),

final as (
    select
        payments.payment_id,
        payments.order_id,
        orders.customer_id,
        payments.payment_method,
        payments.amount,
        payments.created_at
    from payments
    join orders on orders.order_id = payments.order_id
)

select * from final
