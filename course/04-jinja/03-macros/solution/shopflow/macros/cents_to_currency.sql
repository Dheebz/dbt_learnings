{#
    cents_to_currency: turn an integer number of cents into an exact currency amount.

        {{ cents_to_currency('amount_cents') }}   →   cast(amount_cents / 100.0 as decimal(12, 2))
#}
{% macro cents_to_currency(column_name, scale=2) -%}
    cast({{ column_name }} / 100.0 as decimal(12, {{ scale }}))
{%- endmacro %}
