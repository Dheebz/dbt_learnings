# Activity: Pin down the categorical columns

## Objective

ShopFlow's models branch on three categorical columns. Make sure each one only holds values the
models know how to handle.

## Instructions

1. Look at the real values:

   ```bash
   dbt show --inline "select status, count(*) from {{ ref('stg_orders') }} group by 1"
   dbt show --inline "select payment_method, status, count(*) from {{ ref('stg_payments') }} group by all"
   ```

2. In `_staging__models.yml`, add `accepted_values` tests (with `arguments: values:`) to:
   - `stg_orders.status`: the five statuses;
   - `stg_payments.payment_method`: the four methods (add a column entry with a description);
   - `stg_payments.status`: the two attempt statuses (column entry too).
3. Quote every value.
4. Run them, then try one out: insert a new status and watch the test fail.

   ```bash
   dbt test --select stg_orders stg_payments
   ```

   (`mise run lab:load` puts the data back.)

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`

## Expected outcome

Three `accepted_values` tests, `PASS` on the real data, with no deprecation warnings from
`dbt parse`.

## Validation

- **Run checks**: the three tests exist, list exactly the real values, all as strings, with
  arguments nested under `arguments:`.
- **Submit**: a clean `dbt build`, then the grader inserts an order with status `Refunded` and a
  payment by `crypto`. Your tests must catch both, and the payment-status test must still pass.
