# Lesson 1.6: Understanding source()

## Learning objectives

- Exactly what `source()` resolves to, and how it differs from `ref()`.
- Source properties worth knowing: `identifier`, `database`, `schema`, `meta`.
- The layering rule: **only staging touches sources**, one staging model per source table.

## The concept

`{{ source('shop', 'orders') }}` looks up the `shop` source's `orders` table in your YAML
and returns its relation:

```text
source('shop', 'orders')
  └─ sources: - name: shop, schema: raw, tables: - name: orders
       └─ "shopflow"  .  "raw"  .  "orders"
          database       schema    identifier (defaults to the table's name)
```

Like `ref()`, it also adds an edge to the DAG. The source becomes a node you can select:

```bash
dbt ls --select source:shop              # all shop sources
dbt ls --select source:shop.orders+      # the orders source and everything built on it
```

| | `source('src', 'table')` | `ref('model')` |
|---|---|---|
| points at | a table **loaded by something else** | a relation **dbt builds** |
| defined in | YAML (`sources:`) | a model file |
| resolves using | the source's database/schema/identifier | the current **target's** schema |
| changes per target? | no: raw is raw | yes: dev vs prod schemas |

## Why it matters: the layering rule

If marts read sources directly, cleaning gets duplicated again and the DAG turns into a
tangle. The convention that keeps big projects sane:

```text
sources ──> staging (1:1) ──> intermediate / marts
  ^             ^
  │             └── the ONLY models allowed to call source()
  └── each source table has exactly ONE staging model
```

Then "who uses raw.payments?" always has one answer: `stg_payments`. When the loader
changes a column, you fix one file.

## How it works: useful source properties

```yaml
sources:
  - name: shop
    schema: raw
    tables:
      - name: order_items
        identifier: ORDER_ITEMS_V2      # the real table name, if it's ugly or changes
        description: One row per product line in an order.
        meta:
          owner: "@checkout-team"       # free-form metadata, shows up in docs
```

`identifier` lets you keep a clean logical name (`source('shop', 'order_items')`) even
when the physical table is called something else. If the loader renames the table, only
the YAML changes.

## Common mistakes

- **`source('shop.orders')`.** It takes **two** arguments: source name, then table name.
- **Calling `source()` from a mart** "just this once". Add a staging model instead.
- **Two staging models for one source table.** Which one is the truth? Merge them.
- **Expecting `source()` to change with `--target`.** It doesn't. Raw data lives where the
  loader puts it.

## Key takeaways

- `source()` → database.schema.identifier from YAML, plus a DAG edge.
- Select sources with `source:<name>` and `source:<name>.<table>+`.
- Only staging calls `source()`, and each source table gets exactly one staging model.

## Knowledge check

1. What does `identifier:` on a source table do?
   - [ ] Adds a unique test
   - [x] Sets the physical table name, while `name:` stays the logical name used in source()
   - [ ] Picks the primary key
   > identifier maps a clean logical name onto whatever the table is really called.

2. Which models should call `source()`?
   - [ ] Any model that needs raw data
   - [x] Only staging models, one per source table
   - [ ] Only marts
   > Staging is the boundary: one place per raw table, everything else uses ref().

3. You run `dbt run --target prod`. What happens to `source('shop', 'orders')`?
   - [x] Nothing: it still points at the raw table defined in YAML
   - [ ] It switches to the prod schema
   - [ ] It errors
   > Sources resolve from their YAML; only ref() follows the target's schema.
