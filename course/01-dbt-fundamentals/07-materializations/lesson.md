# Lesson 1.7: Materialisations

## Learning objectives

- The materialisations dbt Core offers, and the trade-offs between them.
- How to set them per folder in `dbt_project.yml`, and per model with `config()`.
- Which setting wins when several apply (config precedence).

## The concept

A **materialisation** is the strategy dbt uses to persist a model. Same `select`, different DDL:

| Materialisation | What dbt creates | Good for | Watch out for |
|---|---|---|---|
| `view` | `create view … as (select …)` | staging; cheap, always-fresh models | slow if queried a lot or stacked deep |
| `table` | `create table … as (select …)` | marts that dashboards hit | stale until the next `dbt run`, and rebuilt in full every run |
| `incremental` | a table, then only **new/changed** rows on later runs | big event/fact tables | more logic, and needs a full refresh when the logic changes (Module 7) |
| `ephemeral` | **nothing**: inlined as a CTE into models that ref it | small reusable steps | can't be queried or `dbt show`n directly |
| `materialized_view` | a database-managed materialized view | near-real-time on supporting warehouses | **adapter-dependent**: check support before relying on it |

## Why it matters

The choice is a trade-off between **freshness**, **query speed** and **build cost**:

- A **view** costs nothing to build, but every query recomputes it, including every view
  beneath it.
- A **table** costs a full rebuild per run, but reading it is fast.

A common default: **staging = views, marts = tables.** Staging is read only by dbt itself
during the build; marts are read many times a day by people and BI tools.

## How it works

### Per folder: `dbt_project.yml`

```yaml
models:
  shopflow:
    +materialized: view        # project default
    staging:
      +materialized: view      # models/staging/**
    marts:
      +materialized: table     # models/marts/**
```

### Per model: a `config()` block

```sql
-- models/marts/orders_per_day.sql
{{ config(materialized='view') }}

with orders as (
    select * from {{ ref('stg_orders') }}
)
…
```

### Precedence: the most specific wins

```text
config() in the model file          ← wins
  > properties YAML (models: - name: x, config: …)
    > dbt_project.yml, deepest folder first (marts: beats shopflow:)
      > dbt's default (view)
```

So `orders_per_day` stays a **view** even though it lives in `marts/` (tables), because its
own `config()` is more specific.

### Seeing the result

dbt's log says what it built:

```text
OK created sql table model main.customer_orders ....... [OK in 0.04s]
OK created sql view model main.orders_per_day ......... [OK in 0.01s]
```

And the warehouse knows too:

```sql
select table_name, table_type from information_schema.tables where table_schema = 'main';
```

When a model switches from view to table, dbt drops the old view and creates the table for you.

## Common mistakes

- **Forgetting the `+`** in `dbt_project.yml`: `marts: materialized: table` is read as a
  *folder* called `materialized`. dbt warns about an unused config path, and nothing changes.
- **Folder name mismatch**: `mart:` vs `marts/`.
- **Making everything a table** "to be safe". Builds get slower and staging tables just
  duplicate raw.
- **Stacks of views on views on views.** Each query recomputes the whole chain. Materialise
  heavy intermediate steps as tables.
- **Assuming every adapter supports every materialisation.** `materialized_view`, for
  example, varies by warehouse.

## Key takeaways

- `view`, `table`, `incremental`, `ephemeral` (plus adapter-specific ones).
- Default pattern: staging → views, marts → tables. Set it per folder with `+materialized`.
- `config()` in a model overrides folder config. The most specific setting wins.

## Knowledge check

1. In dbt_project.yml, `marts:` sets `+materialized: table`, but `models/marts/x.sql` has `{{ config(materialized='view') }}`. What is x?
   - [ ] A table
   - [x] A view
   - [ ] dbt errors on the conflict
   > config() in the model is the most specific setting, so it wins.

2. Which materialisation creates nothing in the warehouse?
   - [ ] view
   - [x] ephemeral
   - [ ] incremental
   > Ephemeral models are inlined as CTEs into the models that ref them.

3. Why are marts usually tables rather than views?
   - [ ] Views can't have joins
   - [x] They're queried often, so paying the cost once per build is cheaper than on every query
   - [ ] Tables are always fresher
   > Tables trade freshness for fast reads, which is the right trade for heavily-queried marts.
