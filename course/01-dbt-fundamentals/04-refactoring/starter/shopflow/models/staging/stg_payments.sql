-- Staging model for raw payments.
-- Output: payment_id, order_id, payment_method, status, amount (DOLLARS), created_at
with source as (
    select * from {{ source('shop', 'payments') }}
),

renamed as (
    select
        -- your columns here
    from source
)

select * from renamed
