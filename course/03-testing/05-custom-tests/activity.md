# Activity: Paid in full, and never negative

## Objective

Test two of ShopFlow's business rules that no built-in test can express:

1. **Every order past `placed` is paid in full**: its successful payments equal the value of its
   items. (A singular test.)
2. **Amounts, prices and quantities are never negative.** (Your own generic test, used four times.)

## Instructions

1. Finish `workspace/shopflow/tests/assert_orders_are_paid_in_full.sql` (from the starter). It must
   return the non-placed orders whose items total and successful-payments total differ by a cent
   or more. Preview it until it returns nothing:

   ```bash
   dbt show --select assert_orders_are_paid_in_full
   ```

2. Finish `workspace/shopflow/tests/generic/non_negative.sql`: select the rows where the column
   is negative.
3. In `_staging__models.yml`, add column entries (with descriptions) and the `non_negative` test to:
   - `stg_payments.amount`
   - `stg_products.price`
   - `stg_order_items.quantity` and `stg_order_items.unit_price`
4. Run them:

   ```bash
   dbt test --select test_type:singular
   dbt test --select test_name:non_negative
   dbt build
   ```

5. Prove the singular test works: underpay one order, then run it again.

   ```bash
   mise run lab:sql
   update raw.payments set amount_cents = amount_cents - 100 where id = 1;
   .quit
   dbt test --select test_type:singular       # FAIL 1
   mise run lab:load
   ```

## Files

- `workspace/shopflow/tests/assert_orders_are_paid_in_full.sql`
- `workspace/shopflow/tests/generic/non_negative.sql`
- `workspace/shopflow/models/staging/_staging__models.yml`

## Expected outcome

Both custom tests `PASS` on the real data. One underpaid order means `FAIL 1`.

## Validation

- **Run checks**: the singular test uses `ref()` on all three models, `non_negative` is a real
  generic test in `tests/generic/`, and it's applied to all four columns.
- **Submit**: a clean `dbt build`. Then the grader underpays one order by 1.00 (the singular test
  must find exactly that order) and adds a line with quantity −1 (only `non_negative(quantity)`
  may fail).
