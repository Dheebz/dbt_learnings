# Activity: An intermediate layer for orders

## Objective

`customer_orders` and `revenue_by_status` both work out what each order was paid. Move that into
one intermediate model, `int_orders`, and rebuild both marts on it without changing a number.

## Instructions

1. Save what the marts return now:

   ```bash
   dbt show --inline "select customer_id, number_of_orders, lifetime_value from {{ ref('customer_orders') }} order by 1" --limit 5
   dbt show --select revenue_by_status
   ```

2. Configure the new layer in `dbt_project.yml`, under `models: shopflow:`, next to `staging:` and
   `marts:`: `intermediate:` with `+materialized: view` and `+tags: ["intermediate"]`.
3. Create `models/intermediate/int_orders.sql`: one row per order from `stg_orders`, left-joined to
   payments aggregated per order, with `order_id`, `customer_id`, `order_date`, `status`,
   `number_of_payment_attempts`, `amount_paid` (successful payments, 0 if none) and `is_paid`.
4. Describe it in `models/intermediate/_intermediate__models.yml`, with `unique` and `not_null` on
   `order_id`.
5. Rewrite `customer_orders` to read `stg_customers` and `int_orders` only, and `revenue_by_status`
   to read `int_orders` only.
6. Build, then compare with step 1:

   ```bash
   dbt build --select +customer_orders +revenue_by_status
   ```

## Files

- `workspace/shopflow/dbt_project.yml`
- `workspace/shopflow/models/intermediate/int_orders.sql` and `_intermediate__models.yml` (new)
- `workspace/shopflow/models/marts/customer_orders.sql` and `revenue_by_status.sql`

## Expected outcome

```
stg_orders ─┐
            ├─▶ int_orders ─┬─▶ customer_orders  (+ stg_customers)
stg_payments┘               └─▶ revenue_by_status
```

Same numbers as in step 1.

## Validation

- **Run checks**: `int_orders` is in `models/intermediate`, a tagged view, built from `stg_orders` and
  `stg_payments`, documented and tested. The two marts read it. And across the **whole project**,
  only staging reads sources, staging reads nothing else, and no intermediate model reads a mart.
- **Submit**: `dbt build` passes, and both marts match the same numbers computed straight from staging.
