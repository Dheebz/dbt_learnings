# Lesson 1.8: Running dbt models

## Learning objectives

- The core commands: `run`, `build`, `compile`, `show`, `ls`, and when to use each.
- dbt's **node selection** syntax: names, folders, graph operators, methods, `--exclude`.
- How to check what actually ran, using `target/run_results.json`.

## The concept

Rebuilding the whole project is fine for ShopFlow's 8 models. Real projects have hundreds
or thousands, and a full run can take an hour. Day to day you build **exactly what you
changed, plus what depends on it**. That's what selection is for.

### The commands

| Command | Does |
|---|---|
| `dbt run` | builds models (in DAG order) |
| `dbt build` | runs models **and** tests, seeds and snapshots, in DAG order; a failing test stops downstream models |
| `dbt compile` | renders SQL into `target/compiled/` without running anything |
| `dbt show` | runs a model's select and previews the rows, without building anything |
| `dbt ls` | lists what a selection matches. **Use it to check a selector before you run it** |

All of them accept the same `--select` / `--exclude` flags.

## How it works: selection syntax

```bash
dbt run --select customer_orders            # one model, by name
dbt run --select staging                    # a folder (also: path:models/staging)
dbt run --select stg_customers+             # the model AND everything downstream of it
dbt run --select +customer_orders           # the model AND everything upstream of it
dbt run --select 1+customer_orders          # …only 1 generation upstream
dbt run --select @stg_orders                # descendants AND all their ancestors (safe rebuild)
dbt run --select config.materialized:table  # by config
dbt run --select source:shop.payments+      # everything built on a source
dbt run --select marts --exclude orders_per_day
```

Combining selectors:

```bash
dbt run --select stg_orders stg_payments        # space   = union (either)
dbt run --select staging,config.materialized:view  # comma = intersection (both)
```

### What actually ran? `run_results.json`

Every `run` / `build` / `test` writes `target/run_results.json`:

```json
{
  "args": { "which": "run", "select": ["stg_customers+"] },
  "results": [
    { "unique_id": "model.shopflow.stg_customers", "status": "success", "execution_time": 0.02 },
    { "unique_id": "model.shopflow.customer_orders", "status": "success", "execution_time": 0.04 }
  ]
}
```

CI systems and orchestrators read this file to report failures and timings. So does this
lesson's checker.

### A realistic loop

```bash
# you changed stg_customers.sql
dbt ls --select stg_customers+                # 1. what would this touch?
dbt build --select stg_customers+             # 2. rebuild it + children, and run their tests
```

> Later (Module 7) you'll meet `state:modified+`: dbt compares your project with a previous
> manifest and selects *only what changed* plus its children. That's the basis of "slim CI".

## Common mistakes

- **`+` on the wrong side.** `+model` = upstream (parents), `model+` = downstream (children).
- **Selecting a child without its changed parent.** `--select customer_orders` after editing
  `stg_customers` builds the mart on top of the **old** staging view.
- **Running without checking.** `dbt ls --select …` first is free.
- **`dbt run` when you meant `dbt build`.** `run` never executes tests.

## Key takeaways

- `ls` to preview, `run` to build, `build` to build **and** test.
- `model+` downstream, `+model` upstream, `@model` for a safe rebuild. Folders,
  `config.` / `source:` / `path:` methods, `--exclude`, union (space) and intersection (comma).
- `target/run_results.json` records exactly what ran and how it went.

## Knowledge check

1. You edited `stg_orders.sql`. Which selection rebuilds it and everything that depends on it?
   - [ ] `+stg_orders`
   - [x] `stg_orders+`
   - [ ] `@marts`
   > A trailing + selects descendants; a leading + selects ancestors.

2. What's the difference between `dbt run` and `dbt build`?
   - [ ] build is faster
   - [x] build also runs tests (and seeds/snapshots) in DAG order, skipping downstream models when a test fails
   - [ ] run compiles, build executes
   > build = run + test + seed + snapshot, interleaved by the DAG.

3. `dbt run --select staging,config.materialized:view` selects…
   - [ ] staging models OR views
   - [x] models that are in staging AND are views
   - [ ] nothing: commas aren't allowed
   > A comma is an intersection; a space is a union.
