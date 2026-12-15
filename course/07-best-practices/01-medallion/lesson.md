# Lesson 7.1: The medallion architecture

## Learning objectives

- Bronze, silver and gold, and how they map to dbt's sources, staging, intermediate and marts.
- What belongs in each layer, and which way dependencies may point.
- How to add an intermediate layer and refactor marts onto it.

## The concept

The **medallion architecture** sorts data by how refined it is:

| Medallion | dbt layer | ShopFlow | What it holds |
|---|---|---|---|
| 🥉 **Bronze** | sources | `raw.orders`, `raw.payments` | data exactly as it was loaded: never changed |
| 🥈 **Silver** | staging | `stg_orders`, `stg_payments` | one model per source table: renamed, cast, cleaned. No joins, no business logic |
| 🥈 Silver | intermediate | `int_orders` | source tables combined into reusable building blocks |
| 🥇 **Gold** | marts | `customer_orders`, `revenue_by_status` | shaped for people: one row per thing they care about |

The names differ between teams (Databricks says bronze/silver/gold, dbt Labs says
staging/intermediate/marts), but the rule is the same: **each layer reads only from the layer
before it**.

```
sources ──▶ staging ──▶ intermediate ──▶ marts
```

## Why it matters

ShopFlow's marts grew one at a time. Today, `customer_orders` and `revenue_by_status` **each**
join orders to payments and decide what "paid" means. If finance changes that rule (say,
refunds now count against revenue), two models have to change in the same way, and someone
will miss one.

Layers fix this. Logic used by more than one mart moves down into an intermediate model, once.
Marts become short and obvious. And when every layer reads only from the one before, you can
find anything: a cleaning bug is in staging, a business rule is in intermediate, a column name is in a mart.

## How it works

### What goes where

- **Staging**: `select` from **one** `source()`. Rename, cast, lowercase, convert cents. Views,
  because they're cheap.
- **Intermediate**: joins and aggregations that several marts need. Named for what they produce:
  `int_orders`, `int_payments_pivoted_to_orders`. Not for end users, so views or ephemeral.
- **Marts**: what people query. Named for the business: `customer_orders`, `revenue_by_status`.
  Tables, because people read them often.

### Configuring a layer once

Folders carry configuration (lesson 2.2), so a new layer is one block in `dbt_project.yml`:

```yaml
models:
  shopflow:
    staging:
      +materialized: view
    intermediate:
      +materialized: view
      +tags: ["intermediate"]
    marts:
      +materialized: table
```

### Which way dependencies point

| From \ reads | sources | staging | intermediate | marts |
|---|---|---|---|---|
| staging | ✅ | ❌ | ❌ | ❌ |
| intermediate | ❌ | ✅ | ✅ | ❌ |
| marts | ❌ | ✅ | ✅ | ✅ (sparingly) |

Two rules matter most: **only staging calls `source()`**, and **nothing reads "backwards"** (no
intermediate model reads a mart). The DAG then flows left to right in the docs, and every raw
table has exactly one way in.

### Refactoring onto a new layer

Same as any refactor (lesson 1.4): save the old output, move the logic, prove the output hasn't
changed. dbt's contract on `customer_orders` (lesson 2.6) also guards its columns and types
while you work.

## Common mistakes

- **Joins in staging**: staging should stay one-to-one with a source table.
- **Business logic in every mart**: the same `where status = 'success'` copied five times.
- **Marts reading sources**: skipping staging means skipping its cleaning.
- **An intermediate layer for everything**: if only one mart uses it, a CTE in that mart is fine.

## Key takeaways

- Bronze, silver, gold: sources, staging (and intermediate), marts.
- Each layer reads only from the layer before. Only staging calls `source()`.
- Logic several marts share belongs in an intermediate model, once.
- Configure each layer by folder in `dbt_project.yml`.

## Knowledge check

1. Which dbt layer is "bronze"?
   - [x] Sources: raw data, as loaded
   - [ ] Staging
   - [ ] Marts
   > Bronze is untouched raw data. dbt reads it with source().

2. Three marts each join orders to payments the same way. Where should that join live?
   - [ ] In staging
   - [x] In one intermediate model the three marts ref
   - [ ] In a macro
   > Shared business logic belongs in the intermediate layer, built once.

3. Which of these breaks the layer rules?
   - [ ] A mart reading an intermediate model
   - [x] A mart calling source() directly
   - [ ] An intermediate model reading two staging models
   > Only staging models read sources.
