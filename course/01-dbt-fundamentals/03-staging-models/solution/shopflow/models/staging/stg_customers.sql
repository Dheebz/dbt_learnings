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
)

select * from renamed
