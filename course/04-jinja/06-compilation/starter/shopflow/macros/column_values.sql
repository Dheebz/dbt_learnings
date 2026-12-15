{#
    column_values: the distinct values of a column, queried from the warehouse AT COMPILE TIME.

        {% set methods = column_values(ref('stg_payments'), 'payment_method') %}
#}
{% macro column_values(relation, column) %}
    {% set results = run_query("select distinct " ~ column ~ " from " ~ relation ~ " order by 1") %}
    {{ return(results.columns[0].values() | list) }}
{% endmacro %}
