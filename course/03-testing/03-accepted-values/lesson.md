# Lesson 3.3: accepted_values

## Learning objectives

- How to test that a column only holds the values you know how to handle.
- How to write value lists that YAML won't silently change.
- Where to test categorical values, and what to do when a new one appears.

## The concept

Every `case when status = 'shipped'`, every `where status = 'success'`, every
`group by payment_method` in your project **assumes** a fixed set of values. `accepted_values`
turns that assumption into a test:

```yaml
- name: status
  data_tests:
    - accepted_values:
        arguments:
          values: ["placed", "shipped", "completed", "returned", "cancelled"]
```

It compiles to "select the rows whose value is **not in** that list". Any row is a failure.

## Why it matters

Categorical values change **without anyone telling you**. The app team ships refunds, and a
`refunded` status starts appearing. What happens to your models?

- `revenue_by_status` grows a row nobody has defined.
- A `case when` with no `else` puts those orders in `null`.
- `where status in ('completed', 'shipped')` silently drops them from revenue.

None of that errors. `accepted_values` makes it fail loudly, on the day the new value appears.

## How it works

### Where to put it

Test where values are **cleaned**: in staging, after `lower()`, on the column every downstream
model reads. Testing in raw would force you to list `Completed`, `COMPLETED` and `completed`.

### Find the values first

Don't write the list from memory. Ask the data:

```bash
dbt show --inline "select status, count(*) from {{ ref('stg_orders') }} group by 1"
```

### YAML will change your values if you let it

Lesson 2.1 again: `values` is YAML, parsed with YAML 1.1 rules.

```yaml
values: [yes, no]           # ✗ the booleans true and false
values: [GB, NO, SE]        # ✗ NO is false
values: [01, 02]            # ✗ the integers 1 and 2
values: ["yes", "no"]       # ✓ quote every value, every time
```

### Non-string columns

By default dbt quotes each value in the SQL (`status in ('placed', …)`). For a numeric column,
add `quote: false` to the arguments so it compiles to `in (1, 2, 3)`.

### When a new value appears

A failing `accepted_values` test is a **question**, not a bug report: *is this value legitimate?*

- **Yes** (refunds are real): add it to the list, update the docs (`order_status` doc block),
  and check every model that branches on the column.
- **No** (a typo or test data): fix it upstream, or filter it in staging and say so.

You'll make exactly this decision in lesson 3.6.

## Common mistakes

- **Unquoted values** turned into booleans or numbers by YAML.
- **Testing raw columns** with inconsistent casing, then listing every casing.
- **Writing the list from memory**, so it fails on day one, or misses a value you didn't know about.
- **Adding the new value to the list without checking the models** that branch on the column.

## Key takeaways

- `accepted_values` turns "this column only has these values" into a test.
- Put it in staging, on the cleaned column, and build the list from the data.
- Quote every value.
- A failure is a question (is the new value legitimate?), and the answer changes code and docs.

## Knowledge check

1. Which list will dbt read as two strings?
   - [ ] `values: [yes, no]`
   - [x] `values: ["yes", "no"]`
   - [ ] `values: [Yes, No]`
   > Unquoted yes/no (in any case) are booleans in YAML 1.1.

2. Why test `stg_orders.status` rather than `raw.orders.status`?
   - [x] staging has lowercased it, so the list is short and stable
   - [ ] dbt can't test sources
   - [ ] raw tables don't have a status column
   > Test the cleaned column that downstream models read. (dbt can test sources too.)

3. accepted_values on payment_method fails because "apple_pay" appeared, and it's a legitimate new method. What should you do?
   - [ ] Remove the test
   - [ ] Set severity: warn and move on
   - [x] Add it to the list, and check the models and docs that depend on payment_method
   > The test did its job: it surfaced a real change. Now make the project handle it.
