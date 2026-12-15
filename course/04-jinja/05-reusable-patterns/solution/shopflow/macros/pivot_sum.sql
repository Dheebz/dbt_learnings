{#
    pivot_sum: one `sum(case when …)` column per value, the classic pivot.

        {{ pivot_sum('status', ['placed', 'shipped'], suffix='_orders') }}
    →
        sum(case when status = 'placed' then 1 else 0 end) as placed_orders,
        sum(case when status = 'shipped' then 1 else 0 end) as shipped_orders
#}
{% macro pivot_sum(column, values, then_value=1, suffix='') -%}
    {%- for value in values %}
    sum(case when {{ column }} = '{{ value }}' then {{ then_value }} else 0 end) as {{ value }}{{ suffix }}
    {%- if not loop.last %},{% endif %}
    {%- endfor %}
{%- endmacro %}
