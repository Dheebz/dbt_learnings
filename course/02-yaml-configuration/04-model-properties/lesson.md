# Lesson 2.4: Model properties

## Learning objectives

- What a **properties file** is, and how dbt matches its entries to models.
- How to describe and configure models from YAML.
- Where properties config sits in the precedence order.

## The concept

A model's SQL says *what it computes*. Its **properties** say everything else: what it's for,
its columns, its tests, and some of its configs. Properties live in YAML files next to the
models, under a `models:` key:

```yaml
# models/marts/_marts__models.yml
models:
  - name: customer_orders          # must match models/**/customer_orders.sql
    description: One row per customer, with order history and lifetime value.
    config:
      tags: ["finance"]
    columns:                       # lessons 2.6 and Module 3
      - name: customer_id
        description: Primary key.
```

dbt finds **every** `.yml` file under `model-paths` and merges them. The file name doesn't matter
to dbt, and a single file could describe models from any folder. It matters to people, though.

## Why it matters

- **Descriptions** are what make the docs site (next lesson) useful, and what people read before
  trusting a mart.
- **Config in YAML** lets you configure a model without editing its SQL, and keeps configs that
  belong to *documentation* (tags, meta, owners) next to the documentation.
- Properties are where **tests** go in Module 3. Getting the structure right now pays off.

## How it works

### Matching: `name` is the file name

dbt matches `- name: stg_orders` to the model whose file is `stg_orders.sql`, wherever it lives.
If nothing matches, you get only a **warning**:

```text
[WARNING]: Did not find matching node for patch with name 'stg_order' in the 'models'
section of file 'models/staging/_staging__models.yml'
```

…and your description, tests and configs are attached to nothing. Read your `dbt parse` output.

### One file per folder: the convention

dbt Labs' style guide uses one properties file per directory, named after it with a leading
underscore so that it sorts to the top:

```text
models/
  staging/
    _sources.yml              (lesson 1.2)
    _staging__models.yml      ← stg_* properties
    stg_customers.sql
    …
  marts/
    _marts__models.yml        ← mart properties
    customer_orders.sql
```

Some teams prefer one YAML file per model (`stg_orders.yml` beside `stg_orders.sql`). Both are
fine. Pick one and be consistent.

### Config in properties

```yaml
- name: revenue_by_status
  config:
    materialized: table
    tags: ["finance"]
    meta:
      owner: finance-analytics
```

The full precedence order, most specific first:

```text
1. {{ config(...) }} in the model's .sql            ← wins
2. config: in the model's properties YAML           ← this lesson
3. dbt_project.yml, deepest folder first
4. dbt's defaults
```

Remember the merge rules from lesson 2.2: `tags` **add up** across these levels, while `meta`
**merges key by key**. So `revenue_by_status` keeps its folder tag `marts` and gains `finance`,
and its `meta.owner` overrides the project-wide `analytics`.

### `config:`, not the top level

Older projects put `tags:` and `meta:` directly on the model entry. In dbt 1.12, a top-level
`tags:` on a model is **silently ignored**: no warning, no tag. Always nest configs under
`config:`.

```yaml
- name: revenue_by_status
  tags: ["finance"]          # ✗ ignored, no error
  config:
    tags: ["finance"]        # ✓
```

## Common mistakes

- **A typo in `name:`**: the properties go nowhere, with only a warning.
- **Two entries for the same model** in different files: dbt errors (`Found two schema.yml
  entries for the same resource`).
- **Configs outside `config:`**: silently ignored.
- **Generic descriptions** ("The orders model"). Say what *one row* is, and what's been done to
  the data.

## Key takeaways

- Properties = description, columns, tests and config, in YAML, matched to models by `name`.
- Convention: `_<folder>__models.yml` in each folder.
- Properties config beats `dbt_project.yml` but loses to `{{ config() }}`.
- Nest configs under `config:`, and treat "Did not find matching node" as an error.

## Knowledge check

1. `dbt_project.yml` sets `marts: +materialized: table`; the model's properties set `config: materialized: view`; the SQL has no `config()`. What is it?
   - [ ] A table
   - [x] A view
   - [ ] dbt errors on the conflict
   > Properties config is more specific than dbt_project.yml.

2. A properties entry says `- name: stg_order` but the file is `stg_orders.sql`. What happens?
   - [ ] dbt fails to parse
   - [x] A warning, and the properties are applied to nothing
   - [ ] dbt matches the closest name
   > It's only a warning, which is why you should read dbt's output.

3. Where should `tags` go in a model's properties entry?
   - [ ] Directly on the entry, next to `description`
   - [x] Under `config:`
   - [ ] Either. They're equivalent
   > A top-level `tags:` on a model is silently ignored in dbt 1.12.
