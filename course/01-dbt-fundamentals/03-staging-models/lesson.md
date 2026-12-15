# Lesson 1.3: Staging models

## Learning objectives

- What a **staging model** is and the strict rules it follows.
- How to rename, cast and clean a raw table in one place.
- How `{{ source() }}` compiles, and how to check the compiled SQL.

## The concept

A **staging model** is the cleaned-up twin of exactly one source table. It's the only
layer that reads from sources. Everything downstream reads from staging.

```text
source('shop','customers')  ──>  stg_customers  ──>  every model that needs customers
     raw, messy                     clean, typed, consistently named
```

Staging models do a small, predictable set of things:

| ✅ Do | ❌ Don't |
|---|---|
| rename columns (`id` → `customer_id`) | join to other tables |
| cast types (`'2025-01-03'` → `date`) | aggregate (`group by`) |
| clean values (`lower(trim(email))`) | filter out rows (that's a business decision) |
| convert units (cents → dollars) | apply business logic ("active customer") |

## Why it matters

In lesson 0.2 you found that a third of ShopFlow's emails are messy. Without staging,
every model that touches emails has to remember `lower(trim(email))`. With staging, it's
written **once**, and every downstream model gets clean data by default.

Consistent naming pays off too. When every staging model calls its key `<entity>_id`, joins
read naturally: `orders.customer_id = customers.customer_id`.

## How it works

```sql
-- models/staging/stg_customers.sql
with source as (
    select * from {{ source('shop', 'customers') }}
),

renamed as (
    select
        id                        as customer_id,   -- rename: entity_id convention
        first_name,
        last_name,
        lower(trim(email))        as email,         -- clean: one canonical form
        cast(signup_date as date) as signed_up_on,  -- cast: real DATE, past-tense naming
        country_code
    from source
)

select * from renamed
```

`{{ source('shop', 'customers') }}` is **Jinja**: dbt replaces it at compile time. See the
result:

```bash
dbt compile --select stg_customers
cat target/compiled/shopflow/models/staging/stg_customers.sql
```

```sql
with source as (
    select * from "shopflow"."raw"."customers"
), …
```

### Naming conventions

- `stg_<entity>`: plural entity, matching the source table: `stg_customers`, `stg_orders`.
  (Larger projects with many sources use `stg_<source>__<entity>`, e.g.
  `stg_shop__customers`. More in Module 7.)
- Columns: `<entity>_id` for keys, `<event>_at` for timestamps, `<event>_on` for dates,
  `is_` / `has_` for booleans.

## Common mistakes

- **Filtering in staging** (`where email is not null`). Dropping rows is a business
  decision that belongs downstream. Staging should keep every raw row.
- **`select *` in the final CTE without renaming.** Then you haven't staged anything.
- **Cleaning only the obvious cases.** `lower(email)` misses `'  ava@mail.test '`, and
  `trim` matters too.
- **Leaving dates as strings.** Downstream date arithmetic then silently breaks or misbehaves.

## Key takeaways

- One staging model per source table, and staging is the **only** layer that uses `source()`.
- Rename, cast, clean, convert. No joins, no aggregations, no filters.
- Check the compiled SQL in `target/compiled/` to see what `source()` became.

## Knowledge check

1. Which of these belongs in a staging model?
   - [ ] Joining customers to orders
   - [x] Casting `signup_date` from text to date
   - [ ] Keeping only customers with orders
   > Staging renames, casts and cleans; joins and filters belong downstream.

2. What does `{{ source('shop', 'customers') }}` compile to here?
   - [ ] `shop.customers`
   - [x] `"shopflow"."raw"."customers"`
   - [ ] `stg_customers`
   > database (the DuckDB file) + the source's schema (raw) + table name.

3. Why not add `where email is not null` in stg_customers?
   - [ ] Nulls can't be filtered in DuckDB
   - [x] Dropping rows is a business decision; staging should keep every raw row
   - [ ] It would make the model a table
   > Staging is a faithful, cleaned copy. Downstream models decide what to exclude, and why.
