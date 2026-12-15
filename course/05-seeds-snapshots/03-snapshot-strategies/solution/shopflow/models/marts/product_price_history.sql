-- One row per product per price period: what each product cost, and when.
-- Built on products_snapshot; the current price has valid_to = null.
with snapshot as (
    select * from {{ ref('products_snapshot') }}
),

final as (
    select
        id as product_id,
        sku,
        name as product_name,
        {{ cents_to_currency('price_cents') }} as price,
        is_active,
        dbt_valid_from as valid_from,
        dbt_valid_to as valid_to,
        dbt_valid_to is null as is_current,
        coalesce(cast(dbt_is_deleted as boolean), false) as is_deleted
    from snapshot
)

select * from final
