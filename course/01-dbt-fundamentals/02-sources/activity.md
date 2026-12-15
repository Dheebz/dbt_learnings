# Activity: Declare ShopFlow's sources

## Objective

Declare all five raw tables as a dbt source called **`shop`**, so models can stop hard-coding
`raw.*`.

## Instructions

1. Open `workspace/shopflow/models/staging/_sources.yml` (starter provided; it declares
   only `customers` and is missing something important).
2. Complete it:
   - source `name: shop`, with a `description`
   - tell dbt the tables live in the **`raw`** schema
   - add `loader: lab:load` (free-form metadata: who loads this data)
   - declare all five tables: `customers`, `orders`, `order_items`, `products`, `payments`,
     **each with a description**
3. Check what dbt sees:

   ```bash
   dbt ls --resource-type source
   dbt show --inline "select count(*) from {{ source('shop', 'payments') }}"
   ```

   The second command proves the source resolves to a real table. You can use Jinja in
   `--inline` queries too.

## Expected outcome

`dbt ls` lists five `shop` sources, and each one resolves to an existing `raw.*` table.

## Validation

- **Run checks**: parses the project and inspects dbt's manifest: five sources, all in
  schema `raw`, all described.
- **Submit**: on a fresh warehouse, queries every declared source through dbt to prove each
  one points at a real table (this is what catches a missing `schema:` or a typo).
