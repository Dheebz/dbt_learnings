# Lesson 4.1: What is Jinja?

## Learning objectives

- What Jinja is, and **where it runs**: before the warehouse ever sees your SQL.
- The three delimiters: `{{ expressions }}`, `{% statements %}` and `{# comments #}`.
- Variables, expressions, filters, and dbt's built-in context (`target`, `ref`, `this`).

## The concept

You've been writing Jinja since lesson 1.3: `{{ source('shop', 'customers') }}` and
`{{ ref('stg_orders') }}` are Jinja. **Jinja** is a templating language (from Python's web world)
that dbt runs over every model, test, analysis and macro **before** sending anything to the
warehouse:

```text
your .sql file  ──Jinja renders──▶  compiled SQL  ──dbt sends──▶  warehouse
(templates)                         (plain SQL)                   (never sees Jinja)
```

The warehouse never sees a single brace. That's the most important idea in this module: **Jinja
writes SQL text**. It doesn't run inside the query.

## Why it matters

SQL has no variables, no loops and no functions that write other SQL. Jinja adds all of that, so
you can:

- avoid repeating yourself (a list of payment methods in one place, not five);
- write SQL that adapts to its environment (dev vs prod);
- package patterns as **macros** and reuse them across models and projects.

## How it works

### Three delimiters

```sql
{# A Jinja comment: removed entirely from the compiled SQL #}

{% set statuses = ['placed', 'shipped'] %}      {# a STATEMENT: does something, outputs nothing #}

select {{ statuses | length }} as n             {# an EXPRESSION: outputs its value as text #}
```

| Delimiter | Name | Outputs text? | Used for |
|---|---|---|---|
| `{{ … }}` | expression | **yes** | values, `ref()`, macro calls |
| `{% … %}` | statement | no | `set`, `if`, `for`, `macro` |
| `{# … #}` | comment | no | notes that shouldn't reach the SQL |

### Variables and expressions

```sql
{% set shop_name = 'ShopFlow' %}            {# strings, numbers, lists, dicts, booleans #}
{% set vat_rate = 0.2 %}

{{ shop_name }}                  →  ShopFlow
{{ 100 * (1 + vat_rate) }}       →  120.0          (Jinja did the arithmetic)
{{ statuses[0] }}                →  placed
{{ 'big' if 5 > 3 else 'small' }} →  big
```

### Filters

A filter transforms a value, after a pipe:

```sql
{{ shop_name | upper }}                 →  SHOPFLOW
{{ statuses | length }}                 →  2
{{ statuses | join(", ") }}             →  placed, shipped
{{ "  messy " | trim }}                 →  messy
{{ none_value | default('n/a') }}       →  n/a
```

### Text, not values

Because Jinja outputs **text**, *you* decide whether that text is a SQL string, a number or an
identifier:

```sql
where status = {{ status }}          →  where status = shipped      ✗ a column called shipped?
where status = '{{ status }}'        →  where status = 'shipped'    ✓ a string literal
```

### dbt's context

dbt adds its own variables and functions to Jinja:

| | What it gives you |
|---|---|
| `ref('m')`, `source('s', 't')` | a model's or source's relation, and a DAG edge |
| `this` | the relation of the model being built (`"shopflow"."main"."stg_orders"`) |
| `target` | the active profile target: `target.name` (`dev`), `target.schema`, `target.type` (`duckdb`) |
| `var('x')` | a project variable (lesson 4.4) |
| `env_var('X')` | an environment variable |
| `run_started_at`, `invocation_id` | when and which run this is |

### Seeing the result: compile

```bash
dbt compile --select stg_orders         # → target/compiled/shopflow/models/staging/stg_orders.sql
dbt compile --inline "select {{ 1 + 1 }} as two"
```

Reading the compiled SQL is the single most useful Jinja debugging skill (lesson 4.6).

### Analyses

An **analysis** is a `.sql` file in `analyses/`. dbt compiles it (with `ref()` and all) but never
runs it. It's useful for ad-hoc queries you want under version control, and it's the perfect
Jinja playground.

## Common mistakes

- **Forgetting SQL quotes** around string expressions: `'{{ target.name }}'`, not `{{ target.name }}`.
- **`{{ }}` around a statement**: `{{ set x = 1 }}` is an error. Statements use `{% %}`.
- **Thinking Jinja runs per row.** It runs once, at compile time, and produces one SQL string.
- **SQL comments don't hide Jinja**: `-- {{ ref('x') }}` is still rendered, and still adds a DAG
  edge. Use `{# #}` (lesson 4.6).

## Key takeaways

- Jinja renders your files into plain SQL **before** the warehouse sees them.
- `{{ }}` outputs, `{% %}` does, `{# #}` hides.
- Variables, arithmetic, filters and conditionals all run at compile time.
- dbt adds `ref`, `source`, `this`, `target`, `var`, `env_var`, and more.

## Knowledge check

1. What does the warehouse receive for `select {{ 2 * 3 }} as n`?
   - [ ] `select {{ 2 * 3 }} as n`
   - [ ] `select 2 * 3 as n`
   - [x] `select 6 as n`
   > Jinja evaluates the expression at compile time and outputs the result as text.

2. `{% set status = 'shipped' %}`. Which line compiles to valid SQL that filters on the string 'shipped'?
   - [ ] `where status = {{ status }}`
   - [x] `where status = '{{ status }}'`
   - [ ] `where status = {% status %}`
   > Jinja outputs bare text; the SQL quotes must be written around it.

3. Which delimiter produces no output in the compiled SQL?
   - [ ] `{{ … }}`
   - [x] `{# … #}`
   - [ ] Both
   > `{# #}` is a Jinja comment. (`{% %}` statements produce no output either.)
