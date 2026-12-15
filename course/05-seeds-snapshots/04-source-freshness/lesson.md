# Lesson 5.4: Source freshness

## Learning objectives

- Why a model built on stale data is quietly wrong.
- How `loaded_at_field`, `warn_after` and `error_after` describe "fresh enough".
- How to run `dbt source freshness` and read its results.

## The concept

dbt tests check that data is **correct**. They can't tell you it's **current**. If the EL tool
that loads `raw.orders` stopped two days ago, every model still builds, every test still
passes, and the revenue dashboard shows two days of zero sales.

**Source freshness** asks one question of each source table: how long ago was its newest row
loaded?

```yaml
sources:
  - name: shop
    config:
      freshness:
        warn_after: {count: 12, period: hour}
        error_after: {count: 24, period: hour}
    tables:
      - name: orders
        config:
          loaded_at_field: _etl_loaded_at
```

```bash
dbt source freshness
```

dbt runs `select max(_etl_loaded_at) from raw.orders`, compares it with the current time,
and reports **pass**, **warn** or **error**.

## Why it matters

Freshness is the cheapest data-quality check there is, and the one stakeholders notice first.
Run it **before** `dbt build` in production. If it errors, stop and fix the loader, rather than
publishing stale numbers that look fine.

## How it works

### `loaded_at_field`

The column that says when a row arrived. The best choice is a timestamp written by the **loader**
(`_etl_loaded_at`, `_fivetran_synced`, `_loaded_at`). A business timestamp (`created_at`) also works,
but it measures something different. A shop that took no payments overnight looks "stale" even when
the loader is fine.

It has to be a timestamp in UTC (or convertible to one: `loaded_at_field: "cast(loaded_at as timestamp)"`
is allowed).

### `warn_after` and `error_after`

Each is a `count` and a `period` (`minute`, `hour` or `day`). Set them from the loader's schedule:
if it runs hourly, warn after a few hours, error after a day. You can set either one alone.

### Inheritance and opting out

A `freshness` set on the source applies to every table in it. A table overrides it with its own
`freshness`, or opts out with `freshness: null`.

On DuckDB, a table that has a freshness rule but no `loaded_at_field` **fails** the command:

```
Could not compute freshness for source products: no 'loaded_at_field' provided and
duckdb adapter does not support metadata-based freshness checks.
```

(Snowflake, BigQuery, Redshift and Databricks can read a table's last-modified time from metadata.
DuckDB and Postgres can't.)

### `filter`

On a huge table, scanning for `max()` is expensive. `filter: "_etl_loaded_at >= current_date - 3"`
limits the query to recent rows.

### Running it

```bash
dbt source freshness                                  # every source with a rule
dbt source freshness --select source:shop.orders      # one table
```

```
1 of 2 ERROR STALE freshness of shop.payments ............... [ERROR STALE in 0.01s]
2 of 2 ERROR STALE freshness of shop.orders ................. [ERROR STALE in 0.01s]
```

The results go to `target/sources.json`: for each table, its `status`, `max_loaded_at` and
`max_loaded_at_time_ago_in_s`. Lesson 5.5 uses that file to build only what changed.

The command exits non-zero on **error**, so a CI job or scheduler stops there. It exits zero on
**warn**.

## Common mistakes

- **Putting `freshness` at the wrong level**: under `columns:` it does nothing.
- **A rule with no `loaded_at_field`**: the command fails on DuckDB.
- **Thresholds tighter than the loader's schedule**: a daily loader with `error_after: 12 hours`
  errors every afternoon, and soon nobody looks.
- **Running freshness after `dbt build`**: by then the stale numbers are published.

## Key takeaways

- Tests check correctness. Freshness checks that the data is current.
- `loaded_at_field` names the column. `warn_after` and `error_after` set the limits.
- Set the rule once on the source. Tables inherit it, override it, or opt out with `freshness: null`.
- Run `dbt source freshness` before you build, and let an error stop the pipeline.

## Knowledge check

1. All of your tests pass, but the loader stopped yesterday. What catches it?
   - [ ] A not_null test
   - [x] dbt source freshness
   - [ ] dbt compile
   > Tests check the data that's there. Freshness checks when it arrived.

2. A source has a freshness rule, and one of its tables has no timestamp column. On DuckDB, what should you do?
   - [ ] Nothing: dbt skips it
   - [x] Give that table freshness: null
   - [ ] Add a not_null test
   > Without a loaded_at_field, DuckDB can't measure the table, so the command fails on it.

3. Freshness returns warn for shop.payments. What is the command's exit code?
   - [x] 0
   - [ ] 1
   > Only error makes `dbt source freshness` fail, so warnings don't stop a pipeline.
