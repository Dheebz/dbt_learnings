# Activity: Is the shop's data fresh?

## Objective

The EL tool should load the shop's data at least once a day. Make dbt check that it did.

## Instructions

1. In `models/staging/_sources.yml`, give the `shop` source a freshness rule, under its `config:`.
   Warn after **12 hours**, error after **24 hours**.
2. Tell dbt what to measure:
   - `orders`: `loaded_at_field: _etl_loaded_at` (written by the loader).
   - `payments`: `loaded_at_field: created_at` (it has no loader timestamp).
3. Run it:

   ```bash
   dbt source freshness
   ```

   Read the errors for `customers`, `order_items` and `products`. Then opt those three out with
   `freshness: null`, and run it again.
4. Both remaining tables are **ERROR STALE**: the lab's data was loaded long ago. Look at the numbers:

   ```bash
   python -c "import json; [print(r['unique_id'], r['status'], r['max_loaded_at']) for r in json.load(open('target/sources.json'))['results']]"
   ```

5. Simulate a fresh load. In `mise run lab:sql`:

   ```sql
   update raw.orders set _etl_loaded_at = _etl_loaded_at
       + (now() at time zone 'UTC' - interval 2 hour - (select max(_etl_loaded_at) from raw.orders));
   ```

   Run `dbt source freshness` again. orders now passes. What would make payments **warn** rather than
   error?

> Afterwards, `mise run lab:load` restores the original data.

## Files

- `workspace/shopflow/models/staging/_sources.yml`

## Expected outcome

```
1 of 2 ERROR STALE freshness of shop.payments ............... [ERROR STALE in 0.01s]
2 of 2 PASS freshness of shop.orders ........................ [PASS in 0.01s]
```

## Validation

- **Run checks**: `loaded_at_field` on orders and payments, the 12 and 24 hour limits on both, and
  no freshness rule on tables that have no timestamp.
- **Submit**: on the original data both tables error. The grader then simulates a load 2 hours
  ago for orders and 18 hours ago for payments (pass and warn), then a 30-hour stall (error).
