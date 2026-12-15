# Activity: Refactor the legacy models onto staging

## Objective

Remove every hard-coded `raw.*` table from ShopFlow. Build staging for orders and payments,
move the two report models into `models/marts/`, point them at staging with `ref()`, and keep
their output **exactly** the same.

## Instructions

1. **Save a baseline** (so you can audit later):

   ```bash
   dbt show --quiet --output json --select orders_per_day --limit 500 > /tmp/opd_before.json
   dbt show --quiet --output json --select revenue_by_status > /tmp/rbs_before.json
   ```

2. **`models/staging/stg_orders.sql`** (starter provided), from `source('shop', 'orders')`:
   `order_id` (from `id`), `customer_id` (from `user_id`), `order_date`, `status` (**lowercased**).
3. **`models/staging/stg_payments.sql`** (starter provided), from `source('shop', 'payments')`:
   `payment_id`, `order_id`, `payment_method`, `status`, `amount` (**dollars**: `amount_cents / 100.0`),
   `created_at`.
4. **Move** `models/orders_per_day.sql` and `models/revenue_by_status.sql` into
   `models/marts/` and rewrite their import CTEs to use `{{ ref('stg_orders') }}` and
   `{{ ref('stg_payments') }}`. Drop the cleaning they no longer need (staging does it now).
5. Build everything and audit:

   ```bash
   dbt run
   dbt show --quiet --output json --select orders_per_day --limit 500 > /tmp/opd_after.json
   dbt show --quiet --output json --select revenue_by_status > /tmp/rbs_after.json
   diff /tmp/opd_before.json /tmp/opd_after.json && diff /tmp/rbs_before.json /tmp/rbs_after.json && echo "identical ✓"
   ```

   `--quiet` drops dbt's log lines and `--output json` keeps full precision (the table view
   rounds numbers), so any difference `diff` prints is a real change in the data.

## Expected outcome

No model mentions `raw.` any more. Staging models read sources, marts read staging, and
both marts return exactly what they did before.

## Validation

- **Run checks**: no hard-coded `raw.` tables, the right files in the right folders, staging
  depends only on sources, and marts depend only on models.
- **Submit**: builds the whole project on a fresh warehouse, checks the staging outputs
  (lowercase statuses, dollar amounts), and **audits** both marts against the original
  raw-table logic.
