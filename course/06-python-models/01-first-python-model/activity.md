# Activity: Orders by weekday, in Python

## Objective

Marketing wants to know which days of the week customers order on. Build it as ShopFlow's first
Python model.

## Instructions

1. Add pandas to `requirements.txt`, pinned like the rest, and install it:

   ```
   pandas==3.1.2
   ```

   ```bash
   mise run deps
   ```

2. Create `models/marts/orders_by_weekday.py`. Its `model(dbt, session)` function should:
   - read `stg_orders` with `dbt.ref(...).df()`;
   - add `weekday_number` (Monday = 1 … Sunday = 7: `.dt.dayofweek + 1`) and `weekday`
     (`.dt.day_name()`);
   - return one row per weekday with `number_of_orders`, in that column order, sorted Monday first.
3. Build and look at it:

   ```bash
   dbt build --select +orders_by_weekday
   dbt show --select orders_by_weekday
   ```

4. Open `target/compiled/shopflow/models/marts/orders_by_weekday.py`. What did dbt add below your
   function?

## Files

- `workspace/shopflow/requirements.txt`
- `workspace/shopflow/models/marts/orders_by_weekday.py` (new)

## Expected outcome

Seven rows, with columns `weekday_number`, `weekday` and `number_of_orders`, starting with
`1, Monday`.

## Validation

- **Run checks**: pandas is pinned to 3.1.2, and `orders_by_weekday` is a Python model whose only
  parent is `stg_orders`.
- **Submit**: it builds as a table with exactly those columns, and its counts match the same
  calculation done in SQL.
