-- Staging model for raw orders. Output: order_id, customer_id, order_date, status (lowercased)
with source as (
    select * from {{ source('shop', 'orders') }}
),

renamed as (
    select
        -- your columns here
    from source
)

select * from renamed
