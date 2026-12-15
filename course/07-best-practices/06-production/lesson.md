# Lesson 7.6: Production-ready dbt

## Learning objectives

- Targets: `dev` and `prod` in `profiles.yml`, and how to keep them apart.
- A production job: freshness, build and test, docs and artifacts, in that order.
- The practices that keep a dbt project healthy once people depend on it.

## The concept

Everything so far ran in **dev**: your schema, your data, your mistakes. **Production** is where the
tables people read live. It's built by a scheduled **job**, never by hand, from the `main` branch.

dbt tells them apart with **targets**, the outputs in `profiles.yml`:

```yaml
shopflow:
  target: dev                 # the default: what you get without --target
  outputs:
    dev:
      type: duckdb
      path: ../warehouse/shopflow.duckdb
      schema: main
    prod:
      type: duckdb
      path: ../warehouse/shopflow.duckdb
      schema: prod
      threads: 8
```

```bash
dbt build                     # dev
dbt build --target prod       # production
```

Same project, same code: only **where** it's written changes.

## Why it matters

If dev and prod share a schema, every half-finished `dbt run` on your laptop replaces a table a
dashboard is reading. Separate targets make that impossible. And a production job written down as
code (not "the commands Sam runs on Mondays") is reviewable, repeatable and the same every time.

## How it works

### Targets in real life

In the lab, both targets use the same DuckDB file, with different schemas. In a real warehouse,
production is usually a separate **database** or **project**, with its own service account, and the
credentials come from the environment:

```yaml
    prod:
      type: snowflake
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      password: "{{ env_var('DBT_PROD_PASSWORD') }}"
      database: analytics
      schema: marts
```

Code can also check where it's running, with `target.name`. For example, to build on a sample in dev:

```sql
{% if target.name == 'dev' %}
where order_date >= current_date - interval 90 day
{% endif %}
```

### The production job

Order matters: each step guards the next.

```toml
[tasks.prod]
run = [
  "dbt source freshness --target prod",        # 1. stop if the loader stalled (lesson 5.4)
  "dbt build --target prod --fail-fast",        # 2. build and test; stop at the first error
  "dbt docs generate --target prod",            # 3. docs that match production (lesson 7.4)
  "mkdir -p prod_artifacts && cp target/manifest.json target/sources.json prod_artifacts/",
]                                               # 4. state for CI and source_status (7.5, 5.5)
```

- **Freshness first**: publishing yesterday's numbers as today's is worse than publishing nothing.
- **`dbt build`**, not `run` then `test`: a model's tests run before its children build, so a failure
  stops bad data from flowing downstream.
- **`--fail-fast`**: stop the whole job at the first failure, instead of building everything that
  doesn't depend on it.

A scheduler runs this: cron, Airflow, Dagster, GitHub Actions, or dbt Cloud jobs. The scheduler
doesn't matter. The job being code does.

### Practices that keep production healthy

| Practice | Lesson |
|---|---|
| Every model in a layer, named by convention, described | 7.1, 7.2 |
| A primary-key test (`unique` + `not_null`) on every model | 3.2 |
| Contracts on the models other teams depend on | 2.6 |
| Freshness on every source with a load timestamp | 5.4 |
| Exposures for every dashboard people rely on, with owners | 7.4 |
| Every change through a pull request, with slim CI | 7.5 |
| Pinned dbt and packages: the same versions everywhere | 0.3 |
| A periodic `--full-refresh` of incremental models | 7.3 |

## Common mistakes

- **`target: prod` as the default**: one accidental `dbt run` and production is your dev branch.
- **Running production by hand**, from a laptop, from whatever branch is checked out.
- **`dbt run` without tests** in production: broken data gets published, then tested.
- **No freshness check**: the dashboard shows stale numbers, and nobody notices.
- **Production credentials in Git.** Use `env_var()`.

## Key takeaways

- Targets separate dev and prod. `dev` is the default, and they never share a schema.
- The production job: freshness, `dbt build --fail-fast`, docs, save artifacts.
- The job is code, run by a scheduler from `main`.
- Everything in this course (layers, tests, contracts, freshness, exposures, CI) is what makes a
  project production-ready.

## Knowledge check

1. What should profiles.yml's default target be?
   - [x] dev
   - [ ] prod
   - [ ] Whichever you used last
   > Without --target, dbt uses the default. It should never be able to write production by accident.

2. Why does the production job check source freshness before building?
   - [ ] Freshness needs the models to be built first
   - [x] So stale data stops the job instead of being published as current
   - [ ] To make the build faster
   > A failed freshness check ends the job before any table is replaced.

3. What does --fail-fast do?
   - [ ] Skips slow models
   - [x] Stops the whole run at the first failure
   - [ ] Runs tests before models
   > Without it, dbt keeps building everything that doesn't depend on the failure.
