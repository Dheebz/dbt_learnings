# Activity: Choose materialisations

## Objective

Configure ShopFlow so **staging models are views** and **marts are tables**, except
`orders_per_day`, which stays a view via its own `config()` block.

## Instructions

1. In `workspace/shopflow/dbt_project.yml`, under `models: shopflow:`, keep
   `+materialized: view` and add folder configs:
   - `staging:` → `+materialized: view`
   - `marts:` → `+materialized: table`
2. In `models/marts/orders_per_day.sql`, add at the very top:

   ```sql
   {{ config(materialized='view') }}
   ```

   and a short comment saying *why* it's a view.
3. Rebuild everything and read the log: which models are `table` and which are `view`?

   ```bash
   dbt run
   ```

4. Confirm in the warehouse:

   ```bash
   dbt show --inline "select table_name, table_type from information_schema.tables where table_schema = 'main' order by 1"
   ```

## Expected outcome

| model | type |
|---|---|
| `stg_*` (5) | VIEW |
| `customer_orders`, `revenue_by_status` | BASE TABLE |
| `orders_per_day` | VIEW (its own config wins) |

## Validation

- **Run checks**: dbt's resolved config for every model, the `config()` block in
  orders_per_day, and that your own warehouse has been rebuilt to match.
- **Submit**: builds on a fresh warehouse and checks every relation's type in
  `information_schema`.
