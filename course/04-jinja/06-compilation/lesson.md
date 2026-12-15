# Lesson 4.6: Understanding compilation

## Learning objectives

- What dbt does with your files (**parse → compile → execute**) and what Jinja sees at each step.
- The **`execute`** flag, and why `run_query` needs a guard.
- Debugging Jinja by reading compiled SQL: comments, quoting and whitespace.

## The concept

Every model is rendered by Jinja **more than once**:

```text
1. PARSE     dbt renders every file to discover refs, sources and configs → the DAG.
             Nothing is sent to the warehouse. execute = false.
2. COMPILE   for each selected node, render again with real relation names
             → target/compiled/…            execute = true
3. EXECUTE   wrap the compiled SQL in DDL (create table as …) → target/run/…
             and send it to the warehouse.
```

Most Jinja doesn't care which pass it's in. Two things do:

- **`run_query()` and other introspective macros** really query the warehouse. During parsing they
  don't run, and they return `None`.
- **Everything in the file is rendered**, including Jinja inside SQL comments, on every pass.

## Why it matters

Jinja bugs don't look like SQL bugs. They look like confusing errors from the wrong place:

| You see | It actually means |
|---|---|
| `'None' has no attribute 'table'` at parse time | `run_query` result used while parsing, with no `execute` guard |
| `depends on a node named 'x' which was not found` | a `ref('x')`, maybe inside a `--` comment |
| `Referenced column "GB" was not found` | a string written into SQL without quotes |
| `syntax error at or near ")"` | a trailing comma from a loop |

The fix for all of them starts in the same place: **read the compiled SQL**.

## How it works

### Reading compiled SQL

```bash
dbt compile --select top_customers
cat target/compiled/shopflow/models/marts/top_customers.sql   # the select, Jinja rendered
cat target/run/shopflow/models/marts/top_customers.sql        # after a run: the full DDL
dbt compile --inline "{{ pivot_sum('status', ['a', 'b']) }}"  # try a fragment
```

Read it as if you'd written it by hand. Would that SQL work? If not, the Jinja is wrong.

### The `execute` guard

```sql
{% macro column_values(relation, column) %}
    {% if not execute %}
        {{ return([]) }}                       {# parse pass: don't query, return something harmless #}
    {% endif %}
    {% set results = run_query("select distinct " ~ column ~ " from " ~ relation ~ " order by 1") %}
    {{ return(results.columns[0].values() | list) }}
{% endmacro %}
```

- `return()` hands a **value** (here a list) back to the caller, instead of text.
- `~` joins strings in Jinja.
- `run_query` returns an agate table: `.columns[0].values()` is the first column's values.

A model that uses `column_values` now adapts to the data: a new payment method gets its own
column on the next build, with no code change. That's powerful, and it's also a trade-off.
The model's shape now depends on the data, so think twice before contracting it.

### Comments: SQL vs Jinja

```sql
-- select * from {{ ref('old_model') }}       ✗ rendered! adds a dependency, or fails if old_model is gone
{# select * from ref('old_model') #}          ✓ removed before anything is rendered
```

### Whitespace control

Tags on their own lines leave their indentation and newline behind:

```sql
        {% for m in methods %}
        coalesce({{ m }}_amount, 0) as {{ m }}_amount,
        {% endfor %}
```

renders with an indented blank line around every column. A `-` trims whitespace on its side:

```sql
        {%- for m in methods %}
        coalesce({{ m }}_amount, 0) as {{ m }}_amount,
        {%- endfor %}
```

The SQL works either way, but clean compiled SQL is much easier to read when you're debugging,
and it's what your colleagues see in the docs site and in the warehouse's query history.

### Printing from Jinja

```sql
{% do log("methods = " ~ methods, info=true) %}
```

prints to the dbt log as it compiles. It's useful for seeing the value of something mid-template.

## Common mistakes

- **Not reading the compiled SQL**, and debugging Jinja by guesswork.
- **`run_query` without `if execute`**: parse fails, or a macro receives `None`.
- **Jinja inside `--` comments.**
- **Unquoted strings**: `= {{ var('x') }}` instead of `= '{{ var("x") }}'`.
- **Compile-time queries everywhere**: each one is a warehouse round trip on every compile. Use
  them where the data really should shape the SQL.

## Key takeaways

- Parse (execute=false) → compile → execute. Jinja runs in each pass.
- Guard introspective macros with `{% if execute %}`.
- Only `{# #}` hides Jinja; SQL comments don't.
- `target/compiled` is the truth about what your Jinja did. Read it first.

## Knowledge check

1. During dbt's parse step, what does `run_query(...)` return?
   - [ ] The query results
   - [x] None, because nothing is executed while parsing
   - [ ] An error
   > That's why code using its result must be guarded with `if execute`.

2. A model contains `-- {{ ref('legacy_orders') }}`, and legacy_orders was deleted. What happens?
   - [ ] Nothing: it's a comment
   - [x] dbt fails: the ref is rendered and points at a missing node
   - [ ] dbt silently drops the line
   > Jinja doesn't understand SQL comments. Use {# #} to comment out Jinja.

3. Where do you see exactly what SQL dbt sent for a model's select?
   - [ ] models/…
   - [x] target/compiled/…
   - [ ] logs/dbt.log only
   > target/compiled has the rendered select; target/run has the full DDL after a run.
