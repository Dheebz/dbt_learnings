with source as (
    select * from {{ source('shop', 'products') }}
),

renamed as (
    select
        id as product_id,
        sku,
        name as product_name,
        category,
        {{ cents_to_currency('price_cents') }} as price,
        is_active
    from source
)

select * from renamed
