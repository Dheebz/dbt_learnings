# Activity: Every foreign key points at something real

## Objective

Make dbt prove that every foreign key in ShopFlow's staging layer points at a real row.

## Instructions

1. In `_staging__models.yml`, add a column entry (with a description) and a `relationships`
   test for each foreign key, on the **child**:

   | child column | parent |
   |---|---|
   | `stg_orders.customer_id` | `ref('stg_customers')`, field `customer_id` |
   | `stg_payments.order_id` | `ref('stg_orders')`, field `order_id` |
   | `stg_order_items.order_id` | `ref('stg_orders')`, field `order_id` |
   | `stg_order_items.product_id` | `ref('stg_products')`, field `product_id` |

2. Give each new foreign-key column a `not_null` too (`stg_orders.customer_id` already has one).
3. Build and test staging:

   ```bash
   dbt build --select staging
   ```

4. Make an orphan and watch it fail, then reload:

   ```bash
   mise run lab:sql
   insert into raw.orders values (9001, 999, date '2025-12-01', 'completed', now());
   .quit
   dbt test --select stg_orders
   mise run lab:load
   ```

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`

## Expected outcome

Four `relationships` tests `PASS` on the real data, and `FAIL 1` with one injected orphan.

## Validation

- **Run checks**: each foreign key has a `relationships` test pointing at the right parent and field.
- **Submit**: a clean `dbt build`. Then a new customer with no orders (must still **pass**), and an
  order for customer 999 plus a line for product 99 (each must **fail** with exactly one orphan).
