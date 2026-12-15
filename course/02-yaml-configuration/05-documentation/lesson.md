# Lesson 2.5: Documentation and model descriptions

## Learning objectives

- How to write descriptions that answer the questions people actually ask.
- Reusable **doc blocks**, and the `__overview__` homepage.
- How to generate and browse the **docs site**, and persist docs into the warehouse.

## The concept

dbt documentation lives **in the project**, next to the code it describes, under version control.
That's the main reason it stays accurate: the pull request that changes a model also changes its
description.

Three pieces work together:

1. **Descriptions** in properties YAML, on sources, models and columns (lessons 2.3–2.4).
2. **Doc blocks**: longer Markdown, written once in a `.md` file and reused anywhere.
3. **`dbt docs generate`**: builds a static website from your project *and* the warehouse.

## Why it matters

Ask anyone who uses a data platform what slows them down, and you'll hear: *"I don't know which
table to use, or what this column means."* The questions are predictable:

- What is **one row** of this model?
- Which rows are **included and excluded**? (Customers who never ordered? Failed payments?)
- What **units** is this in? Cents or currency? UTC or local time?
- **Who** do I ask?

A good description answers those. "The customer orders model" answers none of them.

## How it works

### Doc blocks

Any `.md` file under your model paths can define named blocks:

```text
{% docs order_status %}
Where the order is in its lifecycle. Always lowercase after staging:

| status | meaning |
|---|---|
| `placed` | ordered but not yet paid |
| … | … |
{% enddocs %}
```

Use one anywhere a description goes, with the `doc()` function:

```yaml
columns:
  - name: status
    description: '{{ doc("order_status") }}'   # quotes! a bare { starts a YAML mapping
```

When `status` flows from `stg_orders` into `revenue_by_status`, both columns can point at the
**same** block, so it's explained once and never drifts.

### The homepage: `__overview__`

A doc block named `__overview__` replaces the docs site's default landing page. Put a short
orientation there: what the business is, where the data comes from, and how the project is
layered.

### Long descriptions in YAML

For a paragraph, use a folded block (lesson 2.1): it reads naturally in the file and renders as
a single line of text:

```yaml
- name: customer_orders
  description: >
    One row per customer, including customers who have never ordered.
    lifetime_value is the sum of their successful payments.
```

Descriptions are Markdown, so links, lists and `code` all render on the site.

### Generating and serving the site

```bash
dbt build                    # the warehouse must exist: the catalog reads it
dbt docs generate            # → target/manifest.json, target/catalog.json, target/index.html
dbt docs serve --port 8081   # a local web server; the lab UI already uses 8765
```

- `manifest.json` holds everything from your **project**: descriptions, configs, lineage.
- `catalog.json` holds what's really in the **warehouse**: column names, types, row counts.

The site merges the two, which is how it can show a column that exists but isn't documented.

### `persist_docs`: docs inside the warehouse

Not everyone opens the docs site. Many people query the warehouse directly, from a BI tool or a
SQL client. `persist_docs` writes your descriptions into the warehouse as **comments**:

```yaml
# dbt_project.yml
models:
  shopflow:
    marts:
      +persist_docs:
        relation: true    # COMMENT ON TABLE …
        columns: true     # COMMENT ON COLUMN …
```

In DuckDB you can then read them with
`select table_name, comment from duckdb_tables()`. Support varies by adapter, so check yours.

## Common mistakes

- **Unquoted `{{ doc(...) }}`**: YAML reads the `{` as a mapping and fails with
  `found unhashable key`.
- **A doc block in a file outside the model paths**: dbt doesn't find it (`Documentation for …
  not found`).
- **Running `docs generate` before building**: the catalog is empty or stale.
- **Copy-pasting the same explanation** onto five columns, then updating one of them.
- **Describing the SQL instead of the data** ("joins orders to payments"). Describe what a
  row means.

## Key takeaways

- Docs live in the repo and are reviewed with the code.
- Doc blocks are written once and reused with `'{{ doc("name") }}'`. `__overview__` is the homepage.
- `dbt docs generate` = manifest (project) + catalog (warehouse) → a static site.
- `persist_docs` puts descriptions where SQL users will see them.

## Knowledge check

1. What does `catalog.json` contain?
   - [ ] Your YAML descriptions
   - [x] What's actually in the warehouse: columns, types, stats
   - [ ] The compiled SQL of every model
   > The catalog is read from the warehouse; the manifest is read from your project.

2. Why must `description: '{{ doc("order_status") }}'` be quoted?
   - [x] An unquoted value starting with `{` is a YAML flow mapping
   - [ ] dbt requires all descriptions to be quoted
   - [ ] So Jinja doesn't render it
   > YAML would read the braces as an (invalid) inline mapping, before Jinja ever sees it.

3. What does a doc block named `__overview__` do?
   - [ ] Documents every model at once
   - [x] Replaces the docs site's homepage
   - [ ] Nothing special: it's just a name
   > `__overview__` is the reserved name for the landing page.
