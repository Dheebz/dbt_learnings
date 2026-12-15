with source as (
    select * from {{ source('shop', 'payments') }}
),

renamed as (
    select
        id as payment_id,
        order_id,
        payment_method,
        status,
        amount_cents / 100.0 as amount,
        created_at
    from source
)

select * from renamed
