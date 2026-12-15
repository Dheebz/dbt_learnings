# Activity: Doc blocks, a homepage, and docs in the warehouse

## Objective

Give ShopFlow a documentation site worth opening, with a homepage and a reusable explanation of
order statuses. Then put the mart descriptions where SQL users will see them: in the warehouse.

## Instructions

1. In `workspace/shopflow/models/_docs.md` (from the starter), write:
   - `__overview__`: a short homepage. What ShopFlow is, where the data comes from, and the
     project's layers.
   - `order_status`: what each of the five statuses (`placed`, `shipped`, `completed`,
     `returned`, `cancelled`) means.
2. Reuse `order_status` as the description of the `status` column in **both** `stg_orders`
   (`_staging__models.yml`) and `revenue_by_status` (`_marts__models.yml`). Use
   `'{{ doc("order_status") }}'` and don't copy the text.
3. Rewrite `customer_orders`' description as a folded (`>`) block that defines
   **`lifetime_value`**: what's included and what isn't.
4. In `dbt_project.yml`, make every mart persist its docs, for both the relation and its columns.
5. Build, generate, and browse:

   ```bash
   dbt build
   dbt docs generate
   dbt docs serve --port 8081     # Ctrl-C to stop
   ```

   Open the lineage graph (bottom right) too.
6. Check that the warehouse now carries your descriptions:

   ```bash
   dbt show --inline "select table_name, comment from duckdb_tables()"
   ```

## Files

- `workspace/shopflow/models/_docs.md`
- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/marts/_marts__models.yml`
- `workspace/shopflow/dbt_project.yml`

## Expected outcome

- The docs site opens on your ShopFlow homepage.
- Both `status` columns show the same order-status table.
- In DuckDB, each mart's comment is its description.

## Validation

- **Run checks** reads the doc blocks from dbt's manifest, makes sure both `status` columns render
  from `doc("order_status")`, checks `persist_docs`, and looks for your generated
  `target/catalog.json`.
- **Submit** builds on a fresh warehouse, then reads the table and column **comments** from DuckDB
  and compares them with your descriptions.
