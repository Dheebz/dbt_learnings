# Activity: Test every model's grain

## Objective

Every one of ShopFlow's nine models should prove its grain. Add the tests, encode one legitimate
exception, and make one rule warn-only.

## Instructions

1. Add `unique` + `not_null` to the grain of every model that doesn't have them yet:

   | model | grain | file |
   |---|---|---|
   | `stg_payments` | `payment_id` | `_staging__models.yml` |
   | `stg_products` | `product_id` | `_staging__models.yml` |
   | `stg_order_items` | `order_item_id` | `_staging__models.yml` |
   | `customer_orders` | `customer_id` | `_marts__models.yml` |
   | `orders_per_day` | `order_date` | `_marts__models.yml` |
   | `revenue_by_status` | `status` | `_marts__models.yml` |
   | `product_sales` | `product_id` | `_product_sales.yml` |

2. Add `not_null` to `stg_orders.customer_id` and `stg_orders.order_date`.
3. Add `not_null` to `customer_orders.first_order_date`, then run `dbt build`. It **fails** on
   clean data. Find out why, then fix it with a `where:` config (not by deleting it).
4. Add `not_null` to `stg_customers.country_code` with **`severity: warn`**.
5. `dbt build` must end with `ERROR=0` **and** `WARN=0`.

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/marts/_marts__models.yml`
- `workspace/shopflow/models/marts/_product_sales.yml`

## Expected outcome

```text
Done. PASS=… WARN=0 ERROR=0 SKIP=0 …
```

## Validation

- **Run checks**: the grain tests on all nine models, the two `stg_orders` not_nulls, the `where`
  and the `severity`.
- **Submit**: a clean `dbt build` on a fresh warehouse. Then the grader loads product 3 twice
  (your tests must catch it in **both** `stg_products` and `product_sales`) and adds a customer
  with no country (your test must **warn**, not fail).
