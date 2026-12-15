# Lesson 2.6: Column definitions

## Learning objectives

- How to document columns, and keep that documentation in step with the real columns.
- `data_type`, and how to find a relation's real column types.
- **Model contracts**: turning column definitions into a guarantee that dbt enforces.

## The concept

A column entry in a properties file can say three kinds of thing:

```yaml
columns:
  - name: lifetime_value                 # which column (must match the model's output)
    description: Sum of successful payments, in currency units.   # what it means
    data_type: decimal(12,2)             # what type it is
    # data_tests: [...]                  # what must be true of it (Module 3)
```

On their own, `description` and `data_type` are **documentation**. dbt doesn't check them. Add a
**contract** and dbt enforces them: the model's output must have exactly these columns, with
exactly these types, or the build fails.

```yaml
- name: customer_orders
  config:
    contract:
      enforced: true
  columns: [...]                           # now a promise, not a description
```

## Why it matters

A mart is an **interface**. Dashboards, exports and other teams' models depend on its columns.
Without a contract, a harmless-looking refactor that renames `lifetime_value` to `ltv`, or turns
a date into a timestamp, only shows up when someone else's dashboard breaks.

With a contract, it fails **your** build first, in **your** pull request, with a table that
explains exactly what changed:

```text
| column_name    | definition_type | contract_type | mismatch_reason     |
| -------------- | --------------- | ------------- | ------------------- |
| surprise       | INTEGER         |               | missing in contract |
| lifetime_value | DOUBLE          | DECIMAL(12,2) | data type mismatch  |
```

## How it works

### Documented ≠ real

dbt doesn't compare your documented columns with the model's real output (unless there's a
contract). So documentation drifts: a column gets renamed in SQL, the YAML keeps the old name,
and the docs site now shows a **ghost column** with no data, beside a real column with no
description. Make updating the YAML part of every SQL change.

### Finding the real types

Ask the warehouse:

```bash
dbt show --inline "select column_name, data_type from information_schema.columns where table_name = 'customer_orders'"
```

…or enforce the contract first and let the error table tell you. Use your warehouse's own type
names (`varchar`, `bigint`, `decimal(12,2)`, `date`); dbt compares them case-insensitively.

### What a contract checks, and what it doesn't

When `contract: {enforced: true}`, before building dbt checks that:

- every column in the model's output is listed, and every listed column is in the output;
- each column's type matches its `data_type`.

It does **not** check the *values*: whether `customer_id` is unique, or whether `lifetime_value`
is ever negative. That's what **tests** are for (Module 3). Contracts check the shape, and tests
check the data.

A contract needs **every** column defined with a `data_type`. Some warehouses also support
`constraints:` (`not_null`, `primary_key`) inside a contract. How much is enforced varies by
adapter, so tests remain the reliable way to check values.

### Fix the model, not the contract

When a contract fails, ask *which side is wrong*. Here, the contract says money is
`decimal(12,2)`, while the model produces a `DOUBLE` because `amount_cents / 100.0` is a float.
The contract is right: floats can't represent money exactly. So the **model** changes:

```sql
cast(coalesce(customer_payments.lifetime_value, 0) as decimal(12, 2)) as lifetime_value
```

### Flow style and commas

Compact column lists are tempting:

```yaml
- {name: customer_id, data_type: integer}            # fine
- {name: lifetime_value, data_type: decimal(12,2)}   # ✗ broken
```

Inside `{…}`, a comma separates entries, so the second line parses as
`data_type: "decimal(12"` plus a stray key `2)`. Use block style for anything with commas.

## Common mistakes

- **Documenting columns by memory**: ghost columns, and real columns left undocumented.
- **Partial contracts**: a contract needs every column listed with a type.
- **"Fixing" a contract failure by loosening the contract**, without asking whether the model is
  what's wrong.
- **Contracting staging models.** Contracts are for *interfaces*: marts that others depend on.
- **Expecting a contract to catch bad data.** It checks the shape, not the values.

## Key takeaways

- Column entries carry `description` and `data_type` (and, in Module 3, tests).
- Without a contract, column docs are only documentation and can drift.
- `contract: {enforced: true}` makes the build fail when the columns or types change.
- Contracts check the shape and tests check the values. You want both on important marts.

## Knowledge check

1. customer_orders has an enforced contract, and someone adds a column to its SQL but not to the YAML. What happens?
   - [ ] The new column is silently dropped
   - [x] The build of customer_orders fails, naming the column
   - [ ] dbt adds it to the YAML automatically
   > Every output column must be in the contract, and every contract column in the output.

2. Which of these does a model contract check?
   - [ ] That customer_id is unique
   - [x] That lifetime_value has type decimal(12,2)
   - [ ] That lifetime_value is never negative
   > Contracts check shape (columns and types). Values are checked by tests.

3. What does `- {name: amount, data_type: decimal(12,2)}` parse to?
   - [ ] data_type: "decimal(12,2)"
   - [x] data_type: "decimal(12" plus a stray key
   - [ ] A YAML syntax error
   > In flow style the comma ends the value. Use block style for types with commas.
