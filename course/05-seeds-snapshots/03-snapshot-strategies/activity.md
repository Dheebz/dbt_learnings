# Activity: Price history for every product

## Objective

Keep a history of every product's **price** and **availability**, including products that are
removed from the catalogue, and give analysts a readable `product_price_history` model.

## Instructions

1. In `snapshots/_snapshots.yml`, add `products_snapshot` on the `shop.products` source:
   - `unique_key: id`;
   - `strategy: check` (look at `raw.products`: there's no updated-at column);
   - `check_cols`: only `price_cents` and `is_active`;
   - `hard_deletes: new_record`;
   - a description, and `unique` + `not_null` on `dbt_scd_id`.
2. Create `models/marts/product_price_history.sql` on top of it, with columns `product_id`, `sku`,
   `product_name`, `price` (via `cents_to_currency`), `is_active`, `valid_from`, `valid_to`,
   `is_current` and `is_deleted`. Describe it in `_marts__models.yml`.
3. Snapshot and build:

   ```bash
   dbt build --select products_snapshot+
   ```

4. Simulate a month of catalogue changes, then snapshot again:

   ```sql
   -- mise run lab:sql
   update raw.products set price_cents = 25900 where id = 1;                       -- price rise
   update raw.products set is_active = false where id = 2;                          -- discontinued
   update raw.products set name = 'Basecamp 4P Family Tent (2026)' where id = 3;    -- rename
   delete from raw.products where id = 20;                                           -- removed
   ```

   ```bash
   dbt build --select products_snapshot+
   dbt show --inline "select * from {{ ref('product_price_history') }} where product_id in (1, 2, 3, 20) order by product_id, valid_from"
   ```

   Which products got a new version, and why didn't product 3?

> Reset your local data and snapshots afterwards with `mise run lab:load`, then `dbt snapshot --full-refresh`.

## Files

- `workspace/shopflow/snapshots/_snapshots.yml`
- `workspace/shopflow/models/marts/product_price_history.sql` (new), `_marts__models.yml`

## Expected outcome

| product_id | price | is_current | is_deleted |
|---|---|---|---|
| 1 | 249.00 | false | false |
| 1 | 259.00 | true | false |
| 3 | 419.00 | true | false |
| 20 | 29.00 | false | false |
| 20 | 29.00 | true | true |

## Validation

- **Run checks**: the snapshot's source, strategy, `check_cols` and `hard_deletes`, and the model's
  dependency on it.
- **Submit**: 20 current products after the first build. Then the grader makes exactly the four
  changes above and checks the number of versions per product, product 1's price history and
  product 20's deleted version.
