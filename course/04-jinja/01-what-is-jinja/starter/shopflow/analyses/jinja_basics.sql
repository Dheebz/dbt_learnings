{#
    Jinja basics. This is an ANALYSIS: dbt compiles it, but never runs it.
    Compile it and read the result:

        dbt compile --select jinja_basics
        cat target/compiled/shopflow/analyses/jinja_basics.sql

    Fill in each TODO so the compiled SQL returns ONE row:
        shop                 'SHOPFLOW'      (shop_name, upper-cased with a filter)
        number_of_statuses   6               (the length of the statuses list, with a filter)
        all_statuses         'placed, shipped, completed, returned, cancelled, refunded'
        price_with_vat       120.0           (100 * (1 + vat_rate), computed by Jinja, not SQL)
        target_name          'dev'           (the name of the target dbt is running against)
        number_of_orders     400             (a count from stg_orders, via ref)
#}
{% set shop_name = 'ShopFlow' %}
{% set statuses = ['placed', 'shipped', 'completed', 'returned', 'cancelled', 'refunded'] %}
{% set vat_rate = 0.2 %}

select
    '{{ shop_name }}' as shop,                  -- TODO: upper-case it with a filter
    0 as number_of_statuses,                    -- TODO
    '' as all_statuses,                         -- TODO
    100 as price_with_vat,                      -- TODO
    'TODO' as target_name,                      -- TODO
    0 as number_of_orders                       -- TODO
