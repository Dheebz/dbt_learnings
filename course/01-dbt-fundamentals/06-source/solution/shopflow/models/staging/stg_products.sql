with source as (
    select * from {{ source('shop', 'products') }}
),

renamed as (
    select
        id as product_id,
        sku,
        name as product_name,
        category,
        price_cents / 100.0 as price,
        is_active
    from source
)

select * from renamed
