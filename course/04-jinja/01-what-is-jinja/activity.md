# Activity: A Jinja playground

## Objective

Complete `analyses/jinja_basics.sql` so that its **compiled** SQL is plain SQL that returns
exactly one row:

| shop | number_of_statuses | all_statuses | price_with_vat | target_name | number_of_orders |
|---|---|---|---|---|---|
| SHOPFLOW | 6 | placed, shipped, completed, returned, cancelled, refunded | 120.0 | dev | 400 |

Every value must come from **Jinja**: a filter, a variable, `target` or `ref()`. Don't type the
answers in.

## Instructions

1. Start the lesson. The starter is in `workspace/shopflow/analyses/jinja_basics.sql`.
2. Compile it and read what Jinja produced:

   ```bash
   dbt compile --select jinja_basics
   cat target/compiled/shopflow/analyses/jinja_basics.sql
   ```

3. Fill in the TODOs one at a time, compiling after each change:
   - `shop`: `shop_name`, through the `upper` filter;
   - `number_of_statuses`: `statuses`, through `length`;
   - `all_statuses`: `statuses`, through `join(", ")`;
   - `price_with_vat`: `100 * (1 + vat_rate)`, computed **inside** `{{ }}`;
   - `target_name`: the current target's name;
   - `number_of_orders`: a scalar subquery counting `{{ ref('stg_orders') }}`.
4. Run the compiled SQL to see your row:

   ```bash
   dbt show --inline "$(cat target/compiled/shopflow/analyses/jinja_basics.sql)"
   ```

## Files

- `workspace/shopflow/analyses/jinja_basics.sql`

## Expected outcome

A compiled file with no braces left in it, returning the row above.

## Validation

- **Run checks** compiles the analysis and looks for the Jinja that does each job: the three
  filters, the arithmetic, `target.name` and `ref()`.
- **Submit** runs the compiled SQL against a fresh warehouse and compares the row, value by value.
