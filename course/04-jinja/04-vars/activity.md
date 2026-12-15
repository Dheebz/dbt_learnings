# Activity: Move business lists into project variables

## Objective

Two lists in ShopFlow's marts are business decisions hiding in SQL:

- which **payment methods** `order_payments` pivots on (a `{% set %}` since lesson 4.2);
- which **order statuses** don't count as sold in `product_sales` (a hard-coded `<> 'cancelled'`).

Move both into project variables.

## Instructions

1. In `dbt_project.yml`, add a top-level `vars:` with:
   - `payment_methods`: `card`, `paypal`, `gift_card`, `bank_transfer`;
   - `excluded_order_statuses`: `cancelled`.
2. In `order_payments.sql`, read the list with `var('payment_methods')` instead of the `{% set %}`
   list.
3. In `product_sales.sql`, replace `orders.status <> 'cancelled'` with a
   `not in (…)` generated from `var('excluded_order_statuses')`, with each status quoted.
4. Compile with an override and read the result:

   ```bash
   dbt compile --select product_sales order_payments --vars '{payment_methods: [card, paypal], excluded_order_statuses: [cancelled, returned]}'
   cat target/compiled/shopflow/models/marts/product_sales.sql
   ```

5. Build with the defaults. Everything should pass exactly as before:

   ```bash
   dbt build
   ```

## Files

- `workspace/shopflow/dbt_project.yml`
- `workspace/shopflow/models/marts/order_payments.sql`
- `workspace/shopflow/models/marts/product_sales.sql`

## Expected outcome

- With the defaults: the same columns and numbers as before.
- With the override: `order_payments` has only `card_amount` and `paypal_amount`, and
  `product_sales` compiles to `not in ('cancelled', 'returned')`.

## Validation

- **Run checks**: the `vars:` values, the `var()` calls (with no lists left in the models), and a
  compile with overrides that must change both models' SQL.
- **Submit**: a fresh build with the defaults, then a run of `product_sales` with
  `excluded_order_statuses: [cancelled, returned]`, with its numbers compared to the raw data.
