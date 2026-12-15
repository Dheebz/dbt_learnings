# Activity: Define the columns and enforce a contract

## Objective

Fully define the columns of `stg_customers` and `customer_orders`, then turn `customer_orders`'
definition into an **enforced contract**, and fix the problem the contract finds.

## Instructions

1. Look up the real columns and types:

   ```bash
   dbt show --inline "select table_name, column_name, data_type from information_schema.columns where table_name in ('stg_customers', 'customer_orders') order by table_name, ordinal_position"
   ```

2. In `_staging__models.yml`, add `columns:` to `stg_customers`: every column, each with a
   `description` and a `data_type`.
3. In `_marts__models.yml`, do the same for **all eight** columns of `customer_orders`, but declare
   `lifetime_value` as **`decimal(12,2)`**, because money is never a float.
4. Enforce the contract on `customer_orders`:

   ```yaml
   config:
     contract:
       enforced: true
   ```

5. Build it, and read the error:

   ```bash
   dbt build --select customer_orders
   ```

   Then decide which side is wrong, the contract or the model, and fix it. (It's the model.)
6. Rebuild until it passes, then confirm the type in the warehouse.

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/marts/_marts__models.yml`
- `workspace/shopflow/models/marts/customer_orders.sql`

## Expected outcome

- `customer_orders` builds with an enforced contract.
- `lifetime_value` is `DECIMAL(12,2)` in DuckDB, and the totals haven't changed.

## Validation

- **Run checks**: no ghost or undocumented columns, every column typed, the contract enforced,
  and `lifetime_value` declared `decimal(12,2)`.
- **Submit** builds on a fresh warehouse, checks the real column type and the revenue total, then
  quietly adds a surprise column to a copy of your model to prove the contract **rejects** it.
