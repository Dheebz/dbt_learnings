with source as (
    select * from {{ source('shop', 'order_items') }}
),

renamed as (
    select
        id as order_item_id,
        order_id,
        product_id,
        quantity,
        {{ cents_to_currency('unit_price_cents') }} as unit_price
    from source
)

select * from renamed
