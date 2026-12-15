{#
    cents_to_currency: turn an integer number of cents into an exact currency amount.

        {{ cents_to_currency('amount_cents') }}   →   cast(amount_cents / 100.0 as decimal(12, 2))

    TODO: give the macro a second argument, `scale`, defaulting to 2,
          and make the body return the cast expression above.
#}
{% macro cents_to_currency(column_name) %}
    {{ column_name }}
{% endmacro %}
