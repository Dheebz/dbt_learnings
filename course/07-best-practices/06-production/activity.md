# Activity: Ship ShopFlow to production

## Objective

Give ShopFlow a production target and a production job, then run it.

## Instructions

1. In `profiles.yml`, give `dev` an explicit `schema: main`, and add a `prod` output: same `type` and
   `path`, `schema: prod`, `threads: 8`. Keep `target: dev`.
2. Check both connect:

   ```bash
   dbt debug
   dbt debug --target prod
   ```

3. In `mise.toml`, add a `[tasks.prod]` with a description, whose `run` list:
   1. checks source freshness against prod;
   2. builds and tests everything with `--target prod --fail-fast`;
   3. generates the docs for prod;
   4. copies `target/manifest.json` and `target/sources.json` into `prod_artifacts/`.
4. Run it:

   ```bash
   mise run prod
   ```

   It stops at step 1. Why? Simulate a fresh load (lesson 5.4) in `mise run lab:sql`:

   ```sql
   update raw.orders set _etl_loaded_at = _etl_loaded_at
       + (now() at time zone 'UTC' - interval 1 hour - (select max(_etl_loaded_at) from raw.orders));
   update raw.payments set created_at = created_at
       + (now() at time zone 'UTC' - interval 1 hour - (select max(created_at) from raw.payments));
   ```

   Run `mise run prod` again.
5. Look at what you built:

   ```bash
   dbt show --inline "select table_schema, count(*) from information_schema.tables group by 1"
   ```

> Afterwards, `mise run lab:load` restores the original data. Commit your work.

## Files

- `workspace/shopflow/profiles.yml`
- `workspace/shopflow/mise.toml`

## Expected outcome

The first run stops with `ERROR STALE`. After the fresh load, the job builds every model into the `prod`
schema, next to (not over) your dev tables in `main`, and saves `prod_artifacts/`.

## Validation

- **Run checks**: a `prod` output with `schema: prod`, `dev` still the default, `dbt debug --target prod`
  connects, and the prod task checks freshness before it builds (both with `--target prod`) and saves the
  manifest.
- **Submit**: the grader simulates a fresh load, then runs each step of your prod task. Every step must
  succeed, the models must be in `prod` and not in `main`, and `prod_artifacts/manifest.json` must exist.
