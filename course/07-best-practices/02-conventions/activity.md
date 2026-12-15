# Activity: A conventions audit

## Objective

Someone added `models/staging/returned_orders.sql` for the returns team. It works, but it breaks
most of ShopFlow's conventions. And three models you wrote in Module 6 were never described. Fix
the whole project.

## Instructions

1. Run the audit and read what it finds:

   ```bash
   mise run lesson:check
   ```

2. Fix `returned_orders`:
   - it's a mart, so move it to `models/marts/returned_orders.sql`;
   - build it on `int_orders` and `stg_customers` instead of `source()`: one row per returned order,
     with `order_id`, `customer_id`, `email`, `order_date` and `amount_paid`;
   - describe it in `models/marts/_marts__models.yml`, with `unique` and `not_null` on `order_id`.
3. Describe every model the audit says has no description.
4. Check again until it's clean, then build:

   ```bash
   mise run lesson:check
   dbt build
   ```

5. Compare emails: what did `raw.customers.email` look like for returned orders, and what do they look
   like now?

## Files

- `workspace/shopflow/models/staging/returned_orders.sql` (starter: move it)
- `workspace/shopflow/models/marts/returned_orders.sql`
- `workspace/shopflow/models/marts/_marts__models.yml`

## Expected outcome

No staging model but `stg_*`, no `source()` outside staging, and a description on every model. One
row in `returned_orders` per returned order, with lowercase, trimmed emails.

## Validation

- **Run checks**: a project-wide audit. Staging holds only `stg_` models, each reading one source.
  Only staging reads sources. Names are snake_case, in a layer folder. Every model is described, and
  `returned_orders.order_id` is tested.
- **Submit**: `dbt build` passes, and `returned_orders` matches the returned orders in `stg_orders`, with
  emails from `stg_customers`.
