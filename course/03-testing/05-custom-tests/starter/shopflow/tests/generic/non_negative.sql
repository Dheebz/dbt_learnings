-- A reusable generic test: fails for every row where the column is negative.
-- Use it like a built-in:   data_tests: [non_negative]
{% test non_negative(model, column_name) %}

-- TODO: select the rows where the column is negative.
-- {{ model }} and {{ column_name }} are filled in for each column the test is applied to.
select 1 as todo where false

{% endtest %}
