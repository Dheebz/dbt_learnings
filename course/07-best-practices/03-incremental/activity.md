# Activity: Only the new payments

## Objective

`successful_payments` (one row per successful payment, with its customer) will grow forever. Build
it incrementally.

## Instructions

1. Create `models/marts/successful_payments.sql`:
   - `config`: `materialized='incremental'`, `unique_key='payment_id'`;
   - successful payments from `stg_payments`, joined to `int_orders` for `customer_id`. Columns:
     `payment_id`, `order_id`, `customer_id`, `payment_method`, `amount`, `created_at`;
   - in an `{% if is_incremental() %}` block, keep only payments with `created_at` at least
     `max(created_at) - interval 3 day` from `{{ this }}`.
2. Describe it in `_marts__models.yml`, with `unique` and `not_null` on `payment_id`.
3. First run, then an incremental one. Compare the SQL dbt ran each time:

   ```bash
   dbt build --select +successful_payments
   dbt run --select successful_payments
   cat target/run/shopflow/models/marts/successful_payments.sql
   ```

4. Simulate a day of payments in `mise run lab:sql`: insert a new one, insert one that arrived a day
   late, correct the amount of the newest, and delete the oldest:

   ```sql
   insert into raw.payments
   select 9001, 1, 'card', 'success', 5000, max(created_at) + interval 1 hour from raw.payments;
   insert into raw.payments
   select 9002, 2, 'paypal', 'success', 2500, max(created_at) - interval 1 day from raw.payments;
   delete from raw.payments where id = (select id from raw.payments where status = 'success' order by created_at limit 1);
   ```

5. Run it incrementally, and check: are 9001 and 9002 there? Is the deleted payment still there? Then
   run with `--full-refresh` and check again.

> Afterwards, `mise run lab:load` restores the original data.

## Files

- `workspace/shopflow/models/marts/successful_payments.sql` (new)
- `workspace/shopflow/models/marts/_marts__models.yml`

## Expected outcome

The incremental run reports a handful of rows, not hundreds. Both new payments appear once. The deleted
payment stays until `--full-refresh`.

## Validation

- **Run checks**: incremental with `unique_key: payment_id`, an `is_incremental()` filter that compares with
  `{{ this }}`, parents `stg_payments` and `int_orders`, documented and tested.
- **Submit**: the first run loads every successful payment. The grader then inserts a new and a late
  payment, corrects a recent one and deletes an old one. One incremental run must add exactly the two new
  rows, pick up the correction and keep the old row. `--full-refresh` must then remove it.
