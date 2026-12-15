# Activity: Fix product_return_rates.py

## Objective

`models/marts/product_return_rates.py` should show, for every product that has sold, how many
units were sold, how many came back, and the return rate. It has four mistakes, one for each rule
Python models live by.

## Instructions

1. Run `dbt parse`. Read the error, find the line, fix it. Repeat until `dbt parse` succeeds.
2. Run `dbt build --select +product_return_rates`. Read the error, fix it, and run it again.
3. Look at the result:

   ```bash
   dbt show --inline "select * from {{ ref('product_return_rates') }} order by return_rate desc" --limit 5
   ```

Don't rewrite the whole model. Each fix is one or two lines. Write down the error message for each
one: you'll see them again.

## Files

- `workspace/shopflow/models/marts/product_return_rates.py` (starter: fix it)

## Expected outcome

A table, `main.product_return_rates`, with `product_id`, `product_name`, `units_sold`,
`units_returned` and `return_rate`, one row per product that has sold.

## Validation

- **Run checks**, one per mistake, in the order dbt reports them: no Jinja; `model()` returns its
  result; literal `dbt.ref()` calls; a table (or incremental) materialisation, with all three staging models as parents.
- **Submit**: it builds, and every product's units and return rate match the same calculation in SQL.
