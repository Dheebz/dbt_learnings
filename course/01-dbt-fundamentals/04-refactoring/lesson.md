# Lesson 1.4: Refactoring SQL into dbt models

## Learning objectives

- A safe, repeatable workflow for migrating legacy SQL into dbt.
- How to move cleaning logic out of report models and into staging.
- How to **audit** a refactor: prove the output didn't change.

## The concept

ShopFlow has two models that read straight from raw tables and do their own cleaning:

```text
raw.orders   ─────────────────> orders_per_day       (hard-coded raw.orders)
raw.orders   ─┬──────────────> revenue_by_status     (lower(status), cents/100.0, …)
raw.payments ─┘
```

A *refactor* changes the structure without changing the result. The target:

```text
source(shop.orders)   ─> stg_orders   ─┬─> orders_per_day
                                       └─> revenue_by_status
source(shop.payments) ─> stg_payments ─┘
```

## Why it matters

Legacy SQL is where most dbt projects start: a folder of scripts, stored procedures or a
BI tool's custom SQL. Migrating it carelessly changes numbers that executives look at.
Migrating it *methodically* lets you prove that nothing moved, and then every future change
is easier.

## How it works: the refactoring workflow

1. **Migrate as-is.** Get the legacy SQL running as a dbt model, unchanged. (Lessons 0.8 and 1.1.)
2. **Replace hard-coded tables** with `{{ source() }}`.
3. **Pull cleaning into staging.** `lower(status)` and `amount_cents / 100.0` move out of the
   report and into `stg_orders` / `stg_payments`, where every model can share them.
4. **Point the report at staging** with `{{ ref() }}`.
5. **Audit**: compare old and new outputs row by row.

### Meet `ref()`

`{{ ref('stg_orders') }}` means *"the relation built by the model `stg_orders`"*. It's to
models what `source()` is to raw tables. dbt resolves it to `"shopflow"."main"."stg_orders"`
and, crucially, learns that this model **depends on** `stg_orders`, so it builds
`stg_orders` first. (Lesson 1.5 is all about `ref()`.)

```sql
-- models/marts/orders_per_day.sql (after)
with orders as (
    select * from {{ ref('stg_orders') }}
)

select
    order_date,
    count(*) as number_of_orders
from orders
group by order_date
```

### Auditing with `except`

Before you change anything, save the old results:

```bash
dbt show --quiet --output json --select revenue_by_status > /tmp/before.json
```

After the refactor, rebuild and diff. Or, better, compare in SQL. `except` returns rows in
the first set that aren't in the second, so two empty results in both directions mean
**identical**:

```sql
(select * from old_version) except (select * from new_version);
(select * from new_version) except (select * from old_version);
```

### Folder structure

Reports that people query are **marts**. Give them a folder:

```text
models/
├── staging/   _sources.yml, stg_customers.sql, stg_orders.sql, stg_payments.sql
└── marts/     orders_per_day.sql, revenue_by_status.sql
```

dbt doesn't care which folder a model is in: names are global, so moving a file doesn't
change any `ref()`. Folders are for humans, and for folder-level config (lesson 1.7).

## Common mistakes

- **Changing logic while restructuring.** Refactor *or* change behaviour, never both at once,
  or the audit can't tell you anything.
- **Duplicating cleaning** in both staging and the mart (e.g. `lower(lower(status))`). Once
  staging cleans it, downstream just uses it.
- **Marts that still read `source()`.** If a mart needs raw data, it needs a staging model first.
- **Assuming every warehouse divides the same way.** DuckDB's `/` always returns a decimal,
  but Postgres truncates `integer / integer` (`599 / 100 = 5`). `/ 100.0` is correct everywhere.
- **Two files with the same model name** in different folders. dbt errors out, because
  model names must be unique across the project.

## Key takeaways

- Migrate as-is → sources → staging → `ref()` → audit.
- Cleaning lives in staging; marts `ref()` staging and never touch sources.
- An audit (`except` both ways) proves the refactor preserved the results.

## Knowledge check

1. What makes a change a *refactor*?
   - [ ] It makes queries faster
   - [x] It changes the structure but not the results
   - [ ] It adds new columns
   > Refactors preserve behaviour; that's why you audit outputs before and after.

2. `(select * from a) except (select * from b)` returns no rows. What does that prove?
   - [ ] a and b are identical
   - [x] Every row of a is in b. You still need to check b except a
   - [ ] b is empty
   > except is one-directional; run it both ways to prove the two sets are equal.

3. After the refactor, where should `lower(status)` live?
   - [ ] In every mart that uses status
   - [x] Once, in stg_orders
   - [ ] In the source YAML
   > Cleaning happens once in staging; every model that refs stg_orders gets the clean value.
