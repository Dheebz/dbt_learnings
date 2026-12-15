# Lesson 2.3: Understanding sources.yml

## Learning objectives

- Every level of a sources file (**source → table → column**) and what each key means.
- Exactly where dbt looks for a source table: `database`, `schema`, `identifier`.
- Configuring sources (`config:` with `tags` and `meta`), and documenting raw columns.

## The concept

In lesson 1.2 you declared the `shop` source with just enough YAML for `source()` to work. A
sources file can say a lot more. It is the **contract with whoever loads your raw data**:
what exists, who owns it, what each column means, and (Module 5) how fresh it should be.

```yaml
sources:
  - name: shop                         # SOURCE: a group of tables from one system
    description: ShopFlow's app database.
    database: shopflow                 # optional: where the tables live…
    schema: raw                        # …defaults to the source's name if omitted!
    loader: lab:load                   # informational: what lands this data
    config:                            # configs: tags, meta, enabled, freshness (Module 5)
      tags: ["shop"]
      meta:
        owner: platform-team
    tables:
      - name: orders                   # TABLE: the name you use in source('shop', 'orders')
        identifier: ORDERS_V2          # optional: the real table name, if it's awkward
        description: One row per order.
        config:
          tags: ["core"]
        columns:                       # COLUMN: documentation (and, in Module 3, tests)
          - name: user_id
            description: "The customer who placed it: joins to customers.id."
```

## Why it matters

- **Discoverability.** The source descriptions show up in the docs site (lesson 2.5) next to the
  lineage graph. The first question anyone asks about a raw table ("what is `user_id`?",
  "is `amount` in cents?") is answered where they're already looking.
- **Ownership.** `meta.owner` tells people whom to call when the raw data is wrong: usually not
  the analytics team.
- **Selection.** Tags make sources selectable: `dbt ls --select tag:pii` lists everything that
  holds personal data, which is very useful when a privacy audit comes around.

## How it works

### Where does `source('shop', 'orders')` point?

```text
database   = database:   or the target's database (DuckDB: the attached file, "shopflow")
schema     = schema:     or the SOURCE NAME ("shop")      ← the classic surprise
identifier = identifier: or the TABLE NAME ("orders")
```

`identifier` lets you keep a clean name in your code while the warehouse has an ugly one:

```yaml
- name: orders
  identifier: tbl_ORD_2019_final
```

### `config:` on sources, tables and columns

Since dbt 1.10, configs like `tags` and `meta` live under a `config:` key, at whichever level
they apply to. A table inherits its source's configs, and **tags add up**:

```yaml
sources:
  - name: shop
    config:
      tags: ["shop"]                   # every shop table gets "shop"
    tables:
      - name: customers
        config:
          tags: ["pii"]                # customers: ["pii", "shop"]
        columns:
          - name: email
            config:
              meta:
                contains_pii: true     # a boolean: no quotes
```

`meta` is free-form: dbt stores it and shows it in the docs, but doesn't act on it. Teams use it
for owners, SLAs, PII flags, and links to runbooks.

### Documenting raw columns

Column entries are a **list**, and use the column names **as they are in the warehouse**. In raw
that's `user_id` and `amount_cents`, not the `customer_id` and `amount` your staging models rename
them to. dbt doesn't check that documented columns exist, so a typo just documents a ghost.

You don't have to document every raw column. Document the ones with traps: units (cents),
encodings (text dates), inconsistent values (mixed-case statuses) and join keys.

### Selecting sources

```bash
dbt ls --resource-type source                    # every source table
dbt ls --resource-type source --select tag:pii   # just the PII ones
dbt ls --select source:shop.orders+              # a source and everything built from it
```

## Common mistakes

- **Omitting `schema:`**: dbt looks for `shop.orders` and the run fails with "table not found".
- **Using staging names in raw docs**: `customer_id` doesn't exist in `raw.orders`.
- **`columns:` as a mapping** (`columns: {email: …}`) instead of a list: dbt errors with
  `is not of type 'array'`.
- **Quoting booleans in meta**: `contains_pii: "true"` is the string "true", not a boolean.
- **Unquoted `: `** in descriptions, which is very common when describing joins ("joins to: …").

## Key takeaways

- Source → table → column; `config:` (tags, meta) at any level, inherited downwards.
- `schema` defaults to the source name, `identifier` to the table name.
- Document raw columns by their raw names, and focus on the traps.
- Tags turn sources into selectable sets: `tag:pii`.

## Knowledge check

1. A source `name: stripe` has no `schema:`. Where does dbt look for `source('stripe', 'charges')`?
   - [ ] raw.charges
   - [x] stripe.charges
   - [ ] main.charges
   > Without `schema:`, dbt uses the source's name as the schema.

2. The real warehouse table is `ORD_V2_FINAL`, but you want to write `source('shop', 'orders')`. What do you add?
   - [ ] `alias: ORD_V2_FINAL`
   - [x] `identifier: ORD_V2_FINAL`
   - [ ] `schema: ORD_V2_FINAL`
   > `identifier` is the physical table name; `name` stays the one you use in code.

3. The source has `tags: ["shop"]` and its customers table has `tags: ["pii"]`. What are customers' tags?
   - [ ] `["pii"]`
   - [x] `["pii", "shop"]`
   - [ ] `["shop"]`
   > Tags accumulate down the tree.

4. What does dbt do with `meta: {owner: platform-team}`?
   - [ ] Grants that team access to the table
   - [ ] Sends them alerts on failures
   - [x] Stores it in the manifest and shows it in the docs
   > meta is free-form metadata. dbt keeps it, but tools and people act on it.
