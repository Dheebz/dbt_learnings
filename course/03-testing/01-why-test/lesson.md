# Lesson 3.1: Why test data?

## Learning objectives

- Why data breaks even when the SQL is right, and what a dbt **test** actually is.
- How to add your first tests, `unique` and `not_null`, on primary keys.
- How to run tests with `dbt test` and `dbt build`, and read the results.

## The concept

Your SQL can be perfect and your numbers still wrong, because **the data changes under you**:

- the EL tool re-syncs a table and loads some rows **twice**;
- the app team deletes a customer but not their orders;
- a new status value appears that no model knows how to handle;
- a column that was "always filled in" arrives empty.

None of these is a SQL bug. Every one of them silently changes a dashboard. A **data test**
is how dbt notices.

**A dbt test is a query that selects the rows that break a rule.** Zero rows means pass;
any rows means fail. `unique` on `customer_id` compiles to roughly:

```sql
select customer_id, count(*) as n_records
from main.stg_customers
where customer_id is not null
group by customer_id
having count(*) > 1          -- any row here is a duplicate
```

## Why it matters

Without tests, the first person to notice bad data is whoever is looking at the dashboard, often
days later and usually someone senior. With tests, the **build** notices, before anyone else does.

Primary keys come first because everything else depends on them. A duplicated `customer_id`
makes every join to customers **fan out**: revenue gets counted twice and nothing errors.

## How it works

### Declaring tests

Tests are properties of a column, so they go in the properties YAML you wrote in Module 2,
under `data_tests:`:

```yaml
models:
  - name: stg_customers
    columns:
      - name: customer_id
        description: Primary key.
        data_tests:
          - unique        # no value appears twice
          - not_null      # no value is missing
```

`unique` + `not_null` together are the definition of a primary key. Put both on the **grain** of
every model: the column (or columns) that one row is "one of".

> Older projects say `tests:`. dbt 1.8 renamed it `data_tests:` to tell these apart from **unit
> tests** (which check SQL logic against fixed inputs). Both keys work; write `data_tests:`.

### Running tests

```bash
dbt test                              # every test
dbt test --select stg_customers       # the tests on one model
dbt build                             # run + test, in DAG order (see below)
```

```text
1 of 4 PASS not_null_stg_customers_customer_id ......... [PASS in 0.03s]
2 of 4 FAIL 1 unique_stg_customers_customer_id ......... [FAIL 1 in 0.03s]
```

`FAIL 1` means the test query returned **one row**: one duplicated `customer_id` value.

### `dbt test` vs `dbt build`

- `dbt test` tests whatever is **already in the warehouse**.
- `dbt build` runs each model and then **immediately** tests it, before building anything
  downstream. If a test fails, the models downstream of it are **skipped**, so bad data stops
  at the first layer that notices instead of spreading into the marts.

`dbt build` is what you run in production and in CI.

### Test names

dbt names generic tests `<test>_<model>_<column>`, for example `unique_stg_customers_customer_id`.
The compiled SQL for each test is in `target/compiled/shopflow/models/…/` after a run, so you
can read exactly what was checked.

## Common mistakes

- **Testing only marts.** Test as early as possible: staging catches the problem at its source,
  and the error names the right table.
- **Only `unique`, or only `not_null`.** `unique` ignores nulls, so you need both for a key.
- **Running `dbt test` against a stale warehouse**: it tests what's there, not what your code
  would build now. Use `dbt build`.
- **Thinking a passing test proves the data is right.** It proves *that rule* holds today.

## Key takeaways

- Data breaks without any SQL changing. Tests are how you notice first.
- A test is a query that returns failing rows: zero rows passes.
- `unique` + `not_null` on every model's grain, starting in staging.
- `dbt build` = run + test in DAG order, and it skips what's downstream of a failure.

## Knowledge check

1. What does a dbt test query return when the data is good?
   - [x] Zero rows
   - [ ] One row with the value true
   - [ ] The number of rows checked
   > A test selects the rows that break the rule. None means pass.

2. Why put both `unique` and `not_null` on a primary key?
   - [ ] They're the same test, written twice for safety
   - [x] `unique` ignores nulls, so on its own it can't catch missing keys
   - [ ] dbt requires both before a model can be built
   > A key column must be filled in AND distinct: two separate rules.

3. In `dbt build`, a unique test on stg_customers fails. What happens to customer_orders?
   - [ ] It's built anyway, then tested
   - [x] It's skipped, because it's downstream of a failed test
   - [ ] dbt deletes it
   > build tests each model before building its children, which stops bad data from spreading.
