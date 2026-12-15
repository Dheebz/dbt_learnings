# Activity: Complete the staging layer

## Objective

Give every ShopFlow source table its staging model, so the rule "only staging touches
sources, one staging model per source table" holds for the whole project.

## Instructions

1. Look at the gap:

   ```bash
   dbt ls --select source:shop+ --resource-type model
   ```

   `products` and `order_items` have no staging model yet.
2. Create **`models/staging/stg_products.sql`** from `source('shop', 'products')`:
   `product_id`, `sku`, `product_name` (from `name`), `category`, `price` (dollars),
   `is_active`.
3. Create **`models/staging/stg_order_items.sql`** from `source('shop', 'order_items')`:
   `order_item_id`, `order_id`, `product_id`, `quantity`, `unit_price` (dollars).
4. Follow the same `source` → `renamed` CTE pattern as your other staging models.
5. Build and inspect:

   ```bash
   dbt run --select staging
   dbt ls --select source:shop.products+
   ```

## Expected outcome

Five sources, five staging models, one each. No non-staging model calls `source()`.

## Validation

- **Run checks**: each source table has exactly one staging model, only staging models
  depend on sources, and the new models have the right parents.
- **Submit**: builds the staging layer on a fresh warehouse and checks columns, row counts
  and the cents → dollars conversion.
