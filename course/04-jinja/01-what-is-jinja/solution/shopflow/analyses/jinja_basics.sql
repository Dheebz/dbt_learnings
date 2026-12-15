{#
    Jinja basics. This is an ANALYSIS: dbt compiles it, but never runs it.
    Compile it and read the result:

        dbt compile --select jinja_basics
        cat target/compiled/shopflow/analyses/jinja_basics.sql
#}
{% set shop_name = 'ShopFlow' %}
{% set statuses = ['placed', 'shipped', 'completed', 'returned', 'cancelled', 'refunded'] %}
{% set vat_rate = 0.2 %}

select
    '{{ shop_name | upper }}' as shop,
    {{ statuses | length }} as number_of_statuses,
    '{{ statuses | join(", ") }}' as all_statuses,
    {{ 100 * (1 + vat_rate) }} as price_with_vat,
    '{{ target.name }}' as target_name,
    (select count(*) from {{ ref('stg_orders') }}) as number_of_orders
