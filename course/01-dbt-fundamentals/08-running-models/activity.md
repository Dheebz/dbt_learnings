# Activity: Rebuild exactly what changed

## Objective

A teammate just fixed a bug in `stg_customers`. Rebuild **`stg_customers` and everything
downstream of it**, and nothing else, then prove it with `run_results.json`.

## Instructions

1. Preview the selection first:

   ```bash
   dbt ls --select stg_customers+
   ```

   You should see exactly two models. Why isn't `stg_orders` in there?
2. Experiment freely. `dbt ls` never builds anything and doesn't touch `run_results.json`:

   ```bash
   dbt ls --select +customer_orders
   dbt ls --select @stg_orders
   dbt ls --select config.materialized:table
   dbt ls --select marts --exclude orders_per_day
   ```
3. **As your last command**, run the rebuild:

   ```bash
   dbt run --select stg_customers+
   ```

4. Inspect the evidence:

   ```bash
   cat target/run_results.json | python3 -m json.tool | grep -E '"(unique_id|status|which)"'
   ```

## Expected outcome

`target/run_results.json` shows a `run` that built exactly `stg_customers` and
`customer_orders`, both `success`.

## Validation

- **Run checks** reads **your** `workspace/shopflow/target/run_results.json`. It must
  contain exactly the right two models, all successful. If you ran something else
  afterwards, just run the rebuild again.
- **Submit** also confirms your selection matches what dbt says `stg_customers+` means, then
  runs a full **`dbt build`** of the whole project on a fresh warehouse: the end-of-module
  integration test.
