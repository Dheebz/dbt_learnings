{#
    column_values: the distinct values of a column, queried from the warehouse AT COMPILE TIME.

        {% set methods = column_values(ref('stg_payments'), 'payment_method') %}

    dbt renders every model twice: once to PARSE (to find refs and configs: nothing is run,
    so run_query returns None) and once to EXECUTE. Only query when `execute` is true.
#}
{% macro column_values(relation, column) %}
    {% if not execute %}
        {{ return([]) }}
    {% endif %}
    {% set results = run_query("select distinct " ~ column ~ " from " ~ relation ~ " order by 1") %}
    {{ return(results.columns[0].values() | list) }}
{% endmacro %}
