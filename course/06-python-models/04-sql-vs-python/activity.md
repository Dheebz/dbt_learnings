# Activity: Should this be Python?

## Objective

Someone wrote `payment_method_share` in Python. It works, but it's a filter, a group by and a share
of total, and `total_amount` comes out as `DOUBLE`. Rewrite it as SQL.

## Instructions

1. Build the Python version and record its output and types:

   ```bash
   dbt build --select +payment_method_share
   dbt show --select payment_method_share
   dbt show --inline "select column_name, data_type from information_schema.columns where table_name = 'payment_method_share'"
   ```

2. Create `models/marts/payment_method_share.sql` with the same four columns: `payment_method`,
   `number_of_payments`, `total_amount` and `share_of_revenue`. Only successful payments count.
3. Delete `models/marts/payment_method_share.py`.
4. Build it again and compare: same rows, and `total_amount` is now `DECIMAL`.

## Files

- `workspace/shopflow/models/marts/payment_method_share.py` (starter: delete it)
- `workspace/shopflow/models/marts/payment_method_share.sql` (new)

## Expected outcome

Four payment methods, with the same counts and amounts as before, `total_amount` as `DECIMAL`, and
shares that add up to 1.

## Validation

- **Run checks**: the `.py` file is gone, `payment_method_share` is a SQL model built from
  `stg_payments`, and it produces the four columns.
- **Submit**: it builds; `total_amount` is `DECIMAL`; counts and amounts match successful payments
  per method, and each share is its amount divided by the total.
