# Lesson 6.2: Python model structure and configuration

## Learning objectives

- Where a Python model's configuration comes from: `dbt_project.yml`, YAML properties and `dbt.config()`.
- How to read configuration in the model with `dbt.config.get()`.
- How to document and test a Python model like any other.

## The concept

A Python model has no `{{ config(...) }}` block, and no `var()`, because it has no Jinja. It
still has configuration, from the same three places as a SQL model:

```yaml
# dbt_project.yml: folder defaults
models:
  shopflow:
    marts:
      +materialized: table
```

```yaml
# models/marts/_marts__models.yml: this model's properties
models:
  - name: customer_segments
    config:
      vip_threshold: 500
```

```python
# models/marts/customer_segments.py: in the code itself
def model(dbt, session):
    dbt.config(materialized="table")
    vip_threshold = dbt.config.get("vip_threshold")
    ...
```

As for SQL models, the most specific wins: `dbt.config()` in the file, then the YAML properties,
then `dbt_project.yml`.

## Why it matters

A threshold, a list of categories, a model version: these are decisions, and decisions change.
If they're hard-coded in Python, changing one means a code change and a code review. If they're
configuration, they sit next to the model's description, where anyone can find them.

## How it works

### The structure of a Python model file

```python
import pandas as pd  # imports at the top, like any Python file


def helper(df):  # helper functions are fine
    ...


def model(dbt, session):  # exactly one model() function
    dbt.config(materialized="table")  # 1. configuration
    orders = dbt.ref("stg_orders").df()  # 2. inputs
    result = helper(orders)  # 3. transformation
    return result  # 4. one DataFrame out
```

### `dbt.config()` and `dbt.config.get()`

- `dbt.config(key=value, ...)` **sets** configuration, like `{{ config() }}` in SQL.
- `dbt.config.get("key", default)` **reads** it, wherever it was set.

dbt reads both **when it parses the project, without running your code**. It finds the calls in
the source and evaluates their arguments, so the arguments must be **literal values**:

```python
dbt.config.get("vip_threshold")  # fine
key = "vip_threshold"
dbt.config.get(key)  # parse error: only literal arguments
```

The same rule applies to `dbt.ref()` and `dbt.source()`. That's how dbt builds the DAG without
running any Python.

### What else `dbt` gives you

| | |
|---|---|
| `dbt.ref("m")`, `dbt.source("s", "t")` | parents, as DuckDB relations (`.df()` for pandas) |
| `dbt.config(...)`, `dbt.config.get(...)` | set and read configuration |
| `dbt.this` | this model's own relation, `"shopflow"."main"."customer_segments"` |
| `dbt.is_incremental` | `True` when an incremental model is adding to an existing table |

### Variables

`var()` is Jinja, so Python can't call it. But YAML properties **are** rendered with Jinja, so pass
the variable through configuration:

```yaml
- name: customer_segments
  config:
    region: "{{ var('region', 'EU') }}"
```

```python
region = dbt.config.get("region")  # 'EU', or 'US' with --vars '{region: US}'
```

### Properties: docs, tests, meta

A Python model's entry in a properties file is exactly like a SQL model's: `description`,
`columns`, `data_tests`, `config` and `meta`. dbt tests run SQL **against the table** the model
built, so they don't care what language built it.

## Common mistakes

- **Hard-coding a business rule in the code** when it should be configuration.
- **Non-literal arguments** to `dbt.ref`, `dbt.source`, `dbt.config` or `dbt.config.get`.
- **Expecting `var()` or `{{ }}` to work** in a `.py` file.
- **Leaving Python models undocumented** because "they're special": they appear in the docs and
  the DAG like everything else.

## Key takeaways

- Python models take configuration from `dbt_project.yml`, YAML properties and `dbt.config()`.
- `dbt.config.get("key")` reads configuration from wherever it was set.
- Arguments to `dbt.ref`, `dbt.source`, `dbt.config` and `dbt.config.get` must be literals.
- Document and test Python models in YAML exactly like SQL models.

## Knowledge check

1. How does a Python model read a value set under config: in its YAML properties?
   - [ ] var("vip_threshold")
   - [x] dbt.config.get("vip_threshold")
   - [ ] {{ config.get("vip_threshold") }}
   > dbt.config.get() reads configuration wherever it was set. Python models can't use Jinja.

2. Why must dbt.ref() be called with a literal string?
   - [ ] Python doesn't allow variables there
   - [x] dbt finds the calls in the source code when it parses, without running it
   - [ ] So the table names are quoted correctly
   > dbt builds the DAG at parse time, by reading the call arguments from the code.

3. A Python model has a unique test in YAML. What does the test run against?
   - [ ] The DataFrame, in Python
   - [x] The table the model built, in SQL
   - [ ] Nothing: tests only work on SQL models
   > Tests query the built relation, so the model's language doesn't matter.
