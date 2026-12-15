with source as (
    select * from {{ source('shop', 'customers') }}
),

renamed as (
    select
        id as customer_id,
        first_name,
        last_name,
        lower(trim(email)) as email,
        cast(signup_date as date) as signed_up_on,
        country_code
    from source
),

-- The EL tool occasionally re-syncs a customer and lands the same row twice
-- (lesson 3.6). Keep exactly one row per customer_id. The copies are identical
-- once cleaned, so which one survives doesn't matter, but make it deterministic.
deduplicated as (
    select *
    from renamed
    qualify row_number() over (partition by customer_id order by email, signed_up_on) = 1
)

select * from deduplicated
