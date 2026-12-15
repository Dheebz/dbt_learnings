# Activity: Build your first model

## Objective

Create and run ShopFlow's first dbt model, `orders_per_day`: the number of orders placed
on each day.

## Instructions

1. Edit `workspace/shopflow/models/orders_per_day.sql` (starter provided). Return two columns:
   - `order_date`, from `raw.orders`
   - `number_of_orders`, the count of orders on that date
2. Build it from `workspace/shopflow/`:

   ```bash
   dbt run --select orders_per_day
   ```

3. Look at what dbt generated:

   ```bash
   cat target/compiled/shopflow/models/orders_per_day.sql
   cat target/run/shopflow/models/orders_per_day.sql
   ```

4. Query the result:

   ```bash
   dbt show --select orders_per_day --limit 5
   ```

   (Or in `mise run lab:sql`: `select * from main.orders_per_day order by order_date;`.
   Quit the shell before the next `dbt run`: DuckDB allows one writer.)

## Expected outcome

A **view** `main.orders_per_day` in your warehouse with one row per order date, summing to
400 orders.

## Validation

- **Run checks** confirms dbt sees the model, that it's a single select, and that you've run
  it (the view exists in *your* warehouse).
- **Submit** runs `dbt run --select orders_per_day` on a fresh warehouse and compares the
  data with the expected daily counts.
