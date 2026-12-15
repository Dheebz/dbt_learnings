# Activity: One macro for every cents column

## Objective

Three staging models each convert cents with their own `/ 100.0`, which produces a **float**.
Replace all three with one macro, `cents_to_currency`, that returns an exact **decimal**.

## Instructions

1. Finish `workspace/shopflow/macros/cents_to_currency.sql` (from the starter):
   - signature: `cents_to_currency(column_name, scale=2)`;
   - body: `cast(<column_name> / 100.0 as decimal(12, <scale>))`;
   - use `{%- -%}` so it returns just the expression.
2. Try it before using it:

   ```bash
   dbt compile --inline "select {{ cents_to_currency('1999') }} as a, {{ cents_to_currency('1999', scale=3) }} as b"
   dbt show --inline "select typeof({{ cents_to_currency('1999') }}) as type, {{ cents_to_currency('1999') }} as a"
   ```

   The compiled SQL should be one clean line, and the type `DECIMAL(12,2)`.
3. Use it in the three staging models: `stg_payments.amount`, `stg_order_items.unit_price` and
   `stg_products.price`. No `/ 100` should remain in any of them.
4. Document it in a new `workspace/shopflow/macros/_macros.yml` with a `description` and both
   `arguments`.
5. Build everything. The contract on `customer_orders` and all your tests must still pass:

   ```bash
   dbt build
   ```

## Files

- `workspace/shopflow/macros/cents_to_currency.sql`
- `workspace/shopflow/macros/_macros.yml` (new)
- `workspace/shopflow/models/staging/stg_payments.sql`, `stg_order_items.sql`, `stg_products.sql`

## Expected outcome

`amount`, `unit_price` and `price` are `DECIMAL(12,2)` in the warehouse, and every total is
exactly what it was.

## Validation

- **Run checks**: the macro's signature, its output for 1999 cents (through `dbt show`), its use in
  all three models (with no hand-written division left), and its docs.
- **Submit**: a fresh build, then each column's type in `information_schema`, and every total
  compared with the raw cents.
