with source as (
    select * from {{ source('shop', 'payments') }}
),

renamed as (
    select
        id as payment_id,
        order_id,
        payment_method,
        status,
        {{ cents_to_currency('amount_cents') }} as amount,
        created_at
    from source
)

select * from renamed
