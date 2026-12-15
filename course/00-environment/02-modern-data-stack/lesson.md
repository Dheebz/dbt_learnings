# Lesson 0.2: The modern data stack

## Learning objectives

- Name the layers of a modern data stack and the job of each one.
- Explain the difference between **ETL** and **ELT**, and why ELT won.
- Explain why the `raw` layer is kept untouched and what "staging" fixes.

## The concept

A *data stack* is the chain of tools that turns operational data (your app's database,
Stripe, a CRM) into something analysts and models can trust. The "modern" stack is
cloud-or-local, SQL-centred, and split into small tools that each do one job:

```text
┌─────────────┐   ┌─────────────┐   ┌──────────────────────┐   ┌─────────────┐
│ Sources     │──>│ EL          │──>│ Warehouse            │──>│ Consumers   │
│ app DB,APIs │   │ Fivetran,   │   │ raw                  │   │ BI tools,   │
│ files, SaaS │   │ Airbyte,dlt │   │  └─dbt─> staging     │   │ notebooks,  │
└─────────────┘   └─────────────┘   │       └─dbt─> marts  │   │ ML          │
                                    │ Snowflake, BigQuery, │   └─────────────┘
                                    │ Postgres, DuckDB ... │
                                    └──────────────────────┘
  orchestration (Airflow, Dagster, cron, CI) runs the whole chain on a schedule
```

## Why it matters: ETL vs ELT

**ETL** (extract, transform, load) transformed data *before* it reached the warehouse,
usually in a separate ETL server. Warehouses were expensive, so you only stored the result.

**ELT** loads the raw data first and transforms it *inside* the warehouse:

| | ETL | ELT |
|---|---|---|
| Where transforms run | a separate ETL engine | the warehouse itself |
| Raw data kept? | usually not | yes: `raw` is the source of truth |
| Fixing a bug in logic | re-extract from source | just re-run the transform |
| Language | often proprietary / GUI | SQL (+ dbt) |

Because raw data is kept, a bug in your transformation is never fatal. Fix the SQL and
rebuild. That is why dbt can treat models as disposable: it drops and recreates them from
raw every run.

## How it works: the layers inside the warehouse

dbt projects conventionally build three layers on top of raw:

```text
raw.orders          ← landed by EL. NEVER edited by hand or by dbt.
  └─ stg_orders     ← staging: 1:1 with a raw table. rename, cast, clean. no joins.
       └─ int_…     ← intermediate: joins and business logic (optional)
            └─ customer_orders  ← marts: what BI tools and people query
```

The staging layer is where the mess gets fixed, once. For example:

```sql
select
    id                       as customer_id,   -- consistent naming
    lower(trim(email))       as email,         -- one canonical form
    cast(signup_date as date) as signed_up_on  -- real types
from raw.customers
```

> **Bronze / silver / gold** (the *medallion architecture*) is the same idea with different
> names: raw ≈ bronze, staging/intermediate ≈ silver, marts ≈ gold. More in Module 7.

## Common mistakes

- **"Fixing" data in raw.** Never `update raw.customers`. The next load overwrites it, and
  you lose the ability to rebuild. Fix it downstream, in staging.
- **Joining in staging.** Staging stays 1:1 with its source table. Joins belong in
  intermediate or mart models.
- **Skipping staging** and cleaning inside every report query. That's the "before" world
  from lesson 0.1.

## Key takeaways

- Sources → EL → warehouse (raw → staging → marts) → consumers, plus orchestration.
- ELT keeps raw data, so transformations are re-runnable and bugs are recoverable.
- Staging models clean each raw table once. Everything else builds on them.

## Knowledge check

1. In ELT, where do transformations run?
   - [ ] On the source system before extraction
   - [x] Inside the warehouse, after the raw data is loaded
   - [ ] In the BI tool
   > ELT loads first, then transforms in the warehouse, which is exactly where dbt operates.

2. You find bad emails in `raw.customers`. Where should you fix them?
   - [ ] Run an UPDATE on raw.customers
   - [x] In the staging model built on top of raw.customers
   - [ ] In every dashboard that shows emails
   > Raw stays untouched (it's reloaded and is your source of truth); staging is where cleaning happens once.

3. Which layer should a staging model NOT contain?
   - [ ] Renaming columns
   - [ ] Casting types
   - [x] Joins to other tables
   > Staging is 1:1 with a source table. Joins belong in intermediate or mart models.
