{#
    pivot_sum: one `sum(case when …)` column per value, the classic pivot.

        {{ pivot_sum('status', ['placed', 'shipped'], suffix='_orders') }}
    →
        sum(case when status = 'placed' then 1 else 0 end) as placed_orders,
        sum(case when status = 'shipped' then 1 else 0 end) as shipped_orders

    Arguments: column, values (a list), then_value (default 1, which counts rows), suffix (default '').
    TODO: write the body. It's the loop from lesson 4.2, with the specifics replaced by arguments.
#}
{% macro pivot_sum(column, values, then_value=1, suffix='') -%}
{%- endmacro %}
