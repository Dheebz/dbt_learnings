-- Staging model for raw customers: rename, cast, clean. No joins, no filters.
with source as (
    select * from {{ source('shop', 'customers') }}
),

renamed as (
    select
        id,
        first_name,
        last_name,
        email,
        signup_date,
        country_code
    from source
)

select * from renamed
