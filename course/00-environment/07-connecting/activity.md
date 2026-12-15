# Activity: Connect dbt to the warehouse

## Objective

Write `workspace/shopflow/profiles.yml` so dbt connects to **the** ShopFlow warehouse, then
prove it with `dbt debug` and a real query, both on your host and in your container.

## Instructions

1. Edit `workspace/shopflow/profiles.yml` (starter provided):
   - a profile named **`shopflow`** with default `target: dev`
   - an output **`dev`**: `type: duckdb`, `path: ../warehouse/shopflow.duckdb`, `threads: 4`
2. Verify from `workspace/shopflow/`:

   ```bash
   dbt debug
   dbt show --inline "select count(*) as orders from raw.orders"
   ```

   You should see `All checks passed!` and then `400`. If `dbt debug` says *"Cannot open
   file"*, the folder in your path doesn't exist. If the count fails with *"schema raw does
   not exist"*, your path points at the wrong file and DuckDB just created an empty one: fix
   the path and delete the stray `.duckdb` file.
3. Now run the same in your container from lesson 0.6:

   ```bash
   docker compose run --rm dbt debug
   ```

## Expected outcome

`dbt debug` passes on the host and in Docker, and dbt can query `raw.orders` (400 rows).

## Validation

- **Run checks** validates `profiles.yml`'s structure and runs `dbt debug`.
- **Submit** uses a fresh copy with a freshly loaded warehouse: `dbt debug`, a query of
  `raw.orders` through dbt (this catches the wrong-path trap), and `dbt debug` inside your
  Docker container.
