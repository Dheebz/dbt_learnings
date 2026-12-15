# Activity: Keep the history of every order

## Objective

ShopFlow's app overwrites an order's status as it moves along. Finance wants to know what the
status *was* on any given day. Start keeping that history with a **snapshot** of the orders source.

## Instructions

1. In `workspace/shopflow/snapshots/_snapshots.yml` (from the starter), define `orders_snapshot`:
   - `relation`: the `shop` source's `orders` table;
   - `unique_key: id`, `strategy: timestamp`, `updated_at: _etl_loaded_at`;
   - a `description`, and `unique` + `not_null` tests on `dbt_scd_id`.
2. Take the first snapshot, then look at it:

   ```bash
   dbt snapshot
   dbt show --inline "select id, status, dbt_valid_from, dbt_valid_to from {{ ref('orders_snapshot') }} where id = 2"
   ```

3. Play the EL tool. Change an order **and** its load time, snapshot again, and look at order 2 now:

   ```bash
   mise run lab:sql
   update raw.orders set status = 'Completed', _etl_loaded_at = now() where id = 2;
   update raw.orders set status = 'cancelled' where id = 3;   -- no new _etl_loaded_at!
   .quit
   dbt snapshot
   ```

   Order 2 has two versions. Why does order 3 still have only one?

> Your local snapshot now holds a made-up change. That's fine: the grader uses a fresh warehouse.
> To reset yours, run `mise run lab:load`, then `dbt snapshot`.

## Files

- `workspace/shopflow/snapshots/_snapshots.yml`

## Expected outcome

| id | status | dbt_valid_from | dbt_valid_to |
|---|---|---|---|
| 2 | SHIPPED | 2025-08-20 17:39:00 | (when you updated it) |
| 2 | Completed | (when you updated it) | null |

## Validation

- **Run checks**: the snapshot's source, strategy, key and `updated_at`, its docs and tests, and
  that you've taken one.
- **Submit**: the first snapshot on a fresh warehouse holds 400 current rows. Then the grader changes
  order 2 (with a new timestamp) and adds an order, and expects exactly the right history. Finally
  it changes order 3 *without* a new timestamp, which must **not** create a version.
