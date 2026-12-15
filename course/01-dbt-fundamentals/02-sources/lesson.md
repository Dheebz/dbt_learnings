# Lesson 1.2: Sources and raw data

## Learning objectives

- What a dbt **source** is, and why raw tables should be declared rather than hard-coded.
- How to write a `sources:` YAML block: name, schema, tables, descriptions.
- How dbt resolves a source to a real table, and how to list sources.

## The concept

A **source** tells dbt: *"this table exists in the warehouse, something else loads it, and
my project depends on it."* You declare sources once in YAML and reference them in SQL with
`{{ source('shop', 'orders') }}` instead of writing `raw.orders`.

```yaml
# models/staging/_sources.yml
sources:
  - name: shop                  # the name you'll use in source('shop', …)
    description: ShopFlow's production app database.
    schema: raw                 # where the tables actually are in the warehouse
    tables:
      - name: orders            # source('shop', 'orders') → "shopflow"."raw"."orders"
        description: One row per order.
      - name: customers
```

## Why it matters

Hard-coding `raw.orders` works, but:

| `raw.orders` hard-coded | `{{ source('shop', 'orders') }}` |
|---|---|
| dbt has no idea the model depends on it | the dependency appears in the **lineage graph** |
| schema renamed → edit every model | change **one line** of YAML |
| nowhere to document the raw table | descriptions, owners, `loader` metadata |
| no way to check it's up to date | **freshness** checks (Module 5) |
| can't test raw data | tests on sources (Module 3) |

Sources are the **boundary** of your project: everything upstream is someone else's
system; everything downstream is yours.

## How it works

- `name` is a *logical* name for a group of tables, usually the system they come from:
  `shop`, `stripe`, `salesforce`.
- `schema` is where those tables physically live. **If you omit it, dbt assumes the schema
  has the same name as the source**, which is a very common surprise.
- `database` works the same way. In DuckDB it defaults to the attached file (`shopflow`).
- Each table's `name` is the table name in the warehouse. If the real name is awkward, add
  `identifier: tbl_ORD_2019` and keep a nice `name`.

See what dbt understood:

```bash
dbt ls --resource-type source
# source:shopflow.shop.customers
# source:shopflow.shop.orders
# …
```

> **File naming.** dbt reads *every* `.yml` file under `models/`, whatever it's called. By
> convention, sources are declared in `_sources.yml` (or `_shop__sources.yml`) next to the
> staging models that use them. The leading underscore sorts it to the top of the folder.

## Common mistakes

- **Forgetting `schema:`.** dbt then looks for `"shopflow"."shop"."orders"`, which doesn't
  exist. `dbt parse` won't catch it. The error only shows up when a model runs.
- **A typo in a table name.** Again, parsing succeeds. Only querying fails.
- **Declaring the same table twice** (in two files). dbt raises a duplicate-source error.
- **Using sources for your own models.** Sources are for tables dbt *doesn't* build.
  Models use `ref()`.

## Key takeaways

- Declare raw tables as **sources** in YAML. Reference them with `source('name', 'table')`.
- `schema:` (and `database:`) say where they live. The source `name` is logical.
- Sources give you lineage, a single place to change, docs, freshness and tests.

## Knowledge check

1. A source is declared as `name: shop` with no `schema:`. Which schema will dbt look in?
   - [ ] raw
   - [x] shop
   - [ ] main
   > Without `schema:`, dbt uses the source's name as the schema.

2. When should you use `source()` instead of `ref()`?
   - [x] For tables loaded by something other than dbt
   - [ ] For any table in the raw schema, including ones dbt builds
   - [ ] For views
   > source() points at external, loaded tables; ref() points at models dbt builds.

3. A source table's name has a typo. When will you find out?
   - [ ] dbt parse fails
   - [x] When something actually queries it (a model run, dbt show, a test)
   - [ ] Never
   > Parsing only reads YAML; whether the table exists is only discovered when the warehouse is queried.
