# Lesson 3.5: Custom data tests

## Learning objectives

- **Singular tests**: a one-off business rule, written as plain SQL.
- **Custom generic tests**: your own reusable test, written once and applied anywhere.
- How to choose between a singular test, a generic test and a package test.

## The concept

The four built-in tests cover keys, values and joins. Real rules are richer: *every shipped order
is paid in full*, *amounts are never negative*, *refunds never exceed the original payment*. dbt
lets you test **anything you can write as a query** that returns the bad rows.

There are two ways to do it:

| | Singular test | Custom generic test |
|---|---|---|
| What | one `.sql` file in `tests/` | a `{% test %}` block in `tests/generic/` |
| Tests | one specific rule | a rule you can apply to any column |
| Applied | automatically, it *is* the test | in YAML, like `unique` |
| Example | "orders are paid in full" | `non_negative` on four columns |

## Why it matters

The most expensive data bugs break **business rules**, not keys. A payment-import bug that
underpays 1% of orders passes `unique`, `not_null` and `relationships`, and still makes finance's
numbers wrong. Only a test that states the rule ("items total = payments total") catches it.

## How it works

### Singular tests

Any `.sql` file in `tests/` is a test. It selects the rows that break the rule:

```sql
-- tests/assert_orders_are_paid_in_full.sql
with items as (
    select order_id, sum(quantity * unit_price) as items_total
    from {{ ref('stg_order_items') }}
    group by order_id
),
…
select orders.order_id, items.items_total, payments.paid_total
from {{ ref('stg_orders') }} as orders
…
where orders.status <> 'placed'
  and abs(items_total - paid_total) >= 0.01      -- the bad rows
```

- Use `{{ ref() }}`, never table names, so the test joins the DAG and runs after its parents.
- **Return useful columns**: when it fails, the failing rows are your debugging starting point.
- Preview the failing rows while you write it: `dbt show --select assert_orders_are_paid_in_full`.
- A singular test can carry its own config: `{{ config(severity='warn') }}` at the top.

### Custom generic tests

A generic test is a Jinja `test` block with two magic parameters, `model` and `column_name`:

```sql
-- tests/generic/non_negative.sql
{% test non_negative(model, column_name) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
```

Apply it in YAML exactly like a built-in:

```yaml
- name: amount
  data_tests:
    - non_negative
```

Extra parameters become arguments: `{% test at_least(model, column_name, min_value) %}` is used
as `- at_least: {arguments: {min_value: 1}}`. (You'll learn the Jinja properly in Module 4.)

### Selecting tests

```bash
dbt test --select test_type:singular        # only singular tests
dbt test --select test_type:generic         # only generic ones
dbt test --select test_name:non_negative    # every use of one generic test
dbt test --select stg_payments              # every test on a model
```

### Floats and money

`stg_payments.amount` is `amount_cents / 100.0`, which is a float. Comparing float sums with `=`
can fail on a difference of 0.0000001. Compare money with a tolerance (`>= 0.01`), or cast it to
`decimal` first, as `customer_orders` does.

### Packages: don't write what exists

Before writing a generic test, check the packages. `dbt_utils` has `accepted_range`,
`unique_combination_of_columns`, `not_empty_string` and more; `dbt_expectations` has dozens.
Installing a package needs `packages.yml` and `dbt deps`, which comes up in Module 7.

### Data tests vs unit tests

Everything in this module is a **data test**: it checks the *data* currently in the warehouse.
dbt 1.8+ also has **unit tests** (`unit_tests:` in YAML), which check a model's *SQL logic*
against small, hand-written inputs. They're different tools: data tests catch bad data, and unit
tests catch bad logic.

## Common mistakes

- **Returning the good rows.** A test passes on **zero** rows, so select the violations.
- **Hard-coding table names** (`from main.stg_orders`): the test isn't in the DAG and may run before
  the model is rebuilt.
- **Forgetting `coalesce`**: an order with no payments has a null total, and `null <> 10` is null,
  not true, so the order is silently skipped.
- **A generic test outside `tests/generic/`** (or `macros/`): dbt doesn't find it.

## Key takeaways

- If you can write it as a query that returns the bad rows, you can test it.
- Singular = one rule, one file in `tests/`. Generic = a reusable `{% test %}` in `tests/generic/`.
- Use `ref()`, return helpful columns, and mind nulls and floats.
- Check the packages before writing your own generic test.

## Knowledge check

1. When does a singular test pass?
   - [ ] When it returns at least one row
   - [x] When it returns zero rows
   - [ ] When its query doesn't error
   > Like every dbt test, it selects the violations. None means pass.

2. You need the same "never negative" rule on four columns. What should you write?
   - [ ] Four singular tests
   - [x] One custom generic test, applied to each column in YAML
   - [ ] A macro called from each model
   > Generic tests are parameterised by model and column, so you write the rule once.

3. Why compare `abs(items_total - paid_total) >= 0.01` rather than `items_total <> paid_total`?
   - [ ] It's faster
   - [x] The totals are floats; tiny rounding differences would fail an exact comparison
   - [ ] dbt doesn't support <>
   > Floats can't represent most decimals exactly, so compare money with a tolerance (or as decimals).
