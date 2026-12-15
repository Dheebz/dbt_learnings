-- One row per country in the countries seed, including countries with no customers yet.
with countries as (
    select * from {{ ref('countries') }}
),

customers as (
    select customer_id, country_code from {{ ref('stg_customers') }}
),

customer_orders as (
    select customer_id, number_of_orders, lifetime_value from {{ ref('customer_orders') }}
),

final as (
    select
        countries.country_code,
        countries.country_name,
        countries.region,
        count(customers.customer_id) as customers,
        coalesce(sum(customer_orders.number_of_orders), 0) as orders,
        coalesce(sum(customer_orders.lifetime_value), 0) as revenue,
        -- prices include VAT: strip it out with the country's rate from the seed
        cast(coalesce(sum(customer_orders.lifetime_value), 0) / (1 + countries.vat_rate) as decimal(12, 2))
            as revenue_ex_vat
    from countries
    left join customers on customers.country_code = countries.country_code
    left join customer_orders on customer_orders.customer_id = customers.customer_id
    group by countries.country_code, countries.country_name, countries.region, countries.vat_rate
)

select * from final
