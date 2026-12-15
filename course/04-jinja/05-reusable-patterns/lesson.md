# Lesson 4.5: Reusable SQL patterns

## Learning objectives

- How to turn a pattern you've written twice into a macro with arguments.
- How to write macros that generate many lines of SQL, including the comma problem.
- **Packages**, and when to reach for `dbt_utils` instead of writing your own.

## The concept

Lesson 4.3's macro returned one expression. Macros can return **any amount of SQL**: a list of
columns, a CTE, a whole `select`. When you notice the same *shape* of SQL in two models (a pivot,
a deduplication, a date spine), you can extract it:

```sql
{% macro pivot_sum(column, values, then_value=1, suffix='') -%}
    {%- for value in values %}
    sum(case when {{ column }} = '{{ value }}' then {{ then_value }} else 0 end) as {{ value }}{{ suffix }}
    {%- if not loop.last %},{% endif %}
    {%- endfor %}
{%- endmacro %}
```

```sql
select
    order_date,
    {{ pivot_sum('status', var('order_statuses'), suffix='_orders') }},
    count(*) as total_orders
from orders
group by order_date
```

## Why it matters

The first time, write it inline. The second time, notice. The third time, extract it. A good
pattern macro:

- makes each model **shorter and more about intent** ("pivot statuses") than mechanics;
- puts the tricky part (quoting, commas, nulls) in **one tested place**;
- makes the next use **one line**.

## How it works

### From inline loop to macro

Take the working loop and replace each specific thing with an argument:

| in order_payments | becomes |
|---|---|
| `payment_method` | `{{ column }}` |
| `payment_methods` | `values` |
| `amount` | `{{ then_value }}` (default `1`: count rows) |
| `_amount` | `{{ suffix }}` |

Choose defaults that make the common case short: with `then_value=1`, a count needs no extra arguments.

### Commas: a contract with the caller

A macro that returns a list of columns has to decide who writes the commas. The convention:
**the macro puts commas between its own columns; the caller adds one after the call** if more
columns follow:

```sql
    {{ pivot_sum('status', statuses) }},     {# caller's comma #}
    count(*) as total_orders
```

Document it, and test it by compiling with `dbt compile --inline`.

### Arguments are text or values; know which

`column` and `then_value` are written into SQL as-is: they're SQL **expressions**
(`'amount'`, `'quantity * unit_price'`). `values` are **data**, written inside quotes. Mixing these
up is the most common macro bug.

### Macros calling macros, and `run_query`

Macros can call other macros, and they can **query the warehouse at compile time** with
`run_query()`, for example to pivot on whatever values currently exist:

```sql
{% set results = run_query("select distinct payment_method from " ~ ref('stg_payments')) %}
{% if execute %}{% set methods = results.columns[0].values() %}{% endif %}
```

That `execute` guard matters, and lesson 4.6 explains why.

### Packages: patterns other people have already written

Before writing a pattern macro, check the **dbt Package Hub** (hub.getdbt.com). `dbt_utils` alone
has `pivot`, `unpivot`, `star`, `union_relations`, `date_spine`, `generate_surrogate_key`,
`deduplicate`, and many more. Installing one takes two steps:

```yaml
# packages.yml
packages:
  - package: dbt-labs/dbt_utils
    version: [">=1.3.0", "<2.0.0"]
```

```bash
dbt deps       # downloads into dbt_packages/
```

Then call `{{ dbt_utils.pivot(...) }}`. Writing `pivot_sum` yourself here is for learning: in a
real project, weigh "a dependency" against "code you maintain".

## Common mistakes

- **Extracting too early.** One use isn't a pattern.
- **Too many arguments.** A macro with eight flags is a model in disguise.
- **Quoting the wrong arguments**: values need SQL quotes; column names and expressions don't.
- **No docs or examples**: the next person reads the macro's source to learn how to call it.
- **Changing a widely used macro without re-running everything** that calls it: `dbt build`
  after any macro change.

## Key takeaways

- Write it once inline, notice it twice, extract it the third time.
- Replace the specifics with arguments; pick defaults that make the common case short.
- Agree who writes the commas, and test the output with `dbt compile --inline`.
- Check packages like `dbt_utils` before writing your own.

## Knowledge check

1. `pivot_sum(column, values, then_value=1, suffix='')` returns comma-separated columns with no trailing comma. How do you add `count(*)` after it?
   - [ ] `{{ pivot_sum(...) }} count(*)`
   - [x] `{{ pivot_sum(...) }}, count(*)`
   - [ ] Pass count(*) as an argument
   > By convention the caller writes the comma between the macro's output and the next column.

2. In `pivot_sum('payment_method', methods, then_value='amount')`, what is `'amount'`?
   - [ ] A string value to compare against
   - [x] A SQL expression the macro writes into the SQL as-is
   - [ ] The name of the output column
   > then_value is written unquoted into `then {{ then_value }}`, so it's SQL.

3. What does `dbt deps` do?
   - [ ] Lists a model's dependencies
   - [x] Installs the packages listed in packages.yml into dbt_packages/
   - [ ] Deletes unused models
   > Packages are installed with dbt deps, then their macros are available as package_name.macro().
