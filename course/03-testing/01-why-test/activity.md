# Activity: Guard the two most important primary keys

## Objective

Make dbt prove that `customer_id` and `order_id` really are primary keys: **unique** and **never
null**. Then watch what happens when they aren't.

## Instructions

1. In `workspace/shopflow/models/staging/_staging__models.yml`, add `data_tests:` with
   `unique` and `not_null` to:
   - `stg_customers` → `customer_id` (the column entry already exists);
   - `stg_orders` → `order_id` (add a column entry, with a description).
2. Run just those tests, then everything:

   ```bash
   dbt test --select stg_customers stg_orders
   dbt build
   ```

3. **Break it on purpose.** Load customer 42 a second time, then test again:

   ```bash
   mise run lab:sql
   insert into raw.customers select * from raw.customers where id = 42;
   .quit
   dbt test --select stg_customers
   ```

   Read the `FAIL 1`. Then run `dbt build` and see what got **skipped**, and why.
4. Put the data back the way it was:

   ```bash
   mise run lab:load
   ```

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`

## Expected outcome

- 4 tests, `PASS` on the real data.
- With customer 42 duplicated: `FAIL 1 unique_stg_customers_customer_id`, and `customer_orders`
  skipped by `dbt build`.

## Validation

- **Run checks**: both tests on both keys, declared under `data_tests:`.
- **Submit**: the tests pass on a fresh warehouse. The grader then does what you did: it
  duplicates customer 42 and inserts an order with no id, and checks that **your tests catch
  both**.
