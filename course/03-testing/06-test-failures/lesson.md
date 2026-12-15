# Lesson 3.6: Understanding test failures

## Learning objectives

- How to read a failing build, from the summary line down to the failing rows.
- How to investigate failures with compiled test SQL, `dbt show` and `store_failures`.
- How to choose the right response to each failure: fix the model, accept the data, or tune severity.

## The concept

A failing test is the **start** of an investigation, not the end. The test tells you *that* a rule
was broken; the rows tell you *why*; and only then can you decide *what to do*. There are
exactly three good responses, and one bad one:

| The failure is… | Response | Example |
|---|---|---|
| a bug in **your** transformation | **fix the model** | staging doesn't deduplicate a re-synced row |
| a **legitimate change** in the data | **update the test** (and the docs) | the app launched refunds: a new status |
| a **known problem upstream** you can't fix | **tune the severity** (warn, thresholds) and record it | the app deletes customers but keeps their orders |
| *anything* | ~~delete the test~~ | — |

## Why it matters

Under pressure ("the dashboard is broken, make it green") it's tempting to delete or weaken
whatever test is in the way. But a test you remove can't tell you the next time it happens, and
a test you set to `warn` forever is a test nobody reads. Choosing the response *deliberately*, and
writing down why, is what separates a reliable project from a noisy one.

## How it works

### 1. Read the build

```text
13 of 46 FAIL 1 unique_stg_customers_customer_id ............... [FAIL 1 in 0.02s]
21 of 46 FAIL 1 accepted_values_stg_orders_status__placed__… ... [FAIL 1 in 0.02s]
27 of 46 FAIL 1 relationships_stg_orders_customer_id__… ........ [FAIL 1 in 0.03s]
34 of 46 SKIP relation main.orders_per_day ...................... [SKIP]
35 of 46 SKIP relation main.customer_orders ..................... [SKIP]
…
Done. PASS=30 WARN=0 ERROR=3 SKIP=13 NO-OP=0 REUSED=0 TOTAL=46
```

`FAIL n` is the number of rows the test returned. `SKIP` marks models downstream of a failure
that `dbt build` refused to build, so the bad data stopped there.

### 2. Read the test

The compiled SQL of every test is in `target/compiled/shopflow/models/…/`. Open it, or reproduce it
with `dbt show`:

```bash
dbt show --inline "select * from {{ ref('stg_customers') }} where customer_id = 42"
```

### 3. Keep the evidence: `store_failures`

```yaml
# dbt_project.yml
data_tests:
  shopflow:
    +store_failures: true
```

Now every test writes its failing rows to a table in a `<schema>_dbt_test__audit` schema
(`main_dbt_test__audit` here), and the log tells you where:

```sql
select * from main_dbt_test__audit.relationships_stg_orders_96411f…;
```

This is invaluable when a failure happened in last night's production run and the data has
changed since.

### 4. Respond

**Fix the model.** If the same customer arrives twice, staging should return one row per key.
The standard pattern is a window function:

```sql
deduplicated as (
    select *
    from renamed
    qualify row_number() over (partition by customer_id order by email, signed_up_on) = 1
)
```

(`qualify` filters on a window function, the way `having` filters on an aggregate. Where the
copies differ, order by a load timestamp so the newest one wins.)

**Update the test, and the docs.** If `refunded` is a real status, add it to `accepted_values`, add
it to the `order_status` doc block, and check every model that branches on status.

**Tune the severity, with a threshold.** If one orphaned order is a known upstream bug, a hard
failure every night is just noise. But silencing it completely would hide a real outage, so use
thresholds:

```yaml
- relationships:
    arguments:
      to: ref('stg_customers')
      field: customer_id
    config:
      warn_if: ">0"      # any orphan: tell me
      error_if: ">10"    # a flood: something broke, stop the build
```

Write the reason in a comment, with a ticket number if there is one.

### Testing against bad data on purpose

`datasets/bad/` is a copy of ShopFlow's data with three realistic problems. Loading it is a fire
drill: you find out how your project behaves on a bad day *before* the bad day.

```bash
mise run lab:load --dataset bad     # the bad day
mise run lab:load                   # back to normal
```

## Common mistakes

- **Deleting the failing test.** The problem is still there; you just can't see it.
- **`severity: warn` with no threshold**: a flood of orphans would only ever warn.
- **Fixing data in the warehouse by hand** (`delete from raw.customers …`): the next load brings
  it back, and you've destroyed evidence.
- **Deduplicating with `distinct`** when the copies can differ: you'd keep both.
- **Accepting a new value without updating the docs** and the models that branch on it.

## Key takeaways

- Investigate first: build output → compiled test → failing rows (`store_failures`).
- Three responses: fix the model, accept the change, or tune severity with thresholds.
- Never delete a test to get a green build.
- Rehearse bad days with bad data.

## Knowledge check

1. A test fails because the source system started sending a new, legitimate value. What do you do?
   - [ ] Delete the test
   - [ ] Set its severity to warn permanently
   - [x] Add the value to the test, update the docs, and check the models that use the column
   > The data changed legitimately, so the test, docs and logic must change with it.

2. What does `store_failures: true` do?
   - [x] Saves each test's failing rows to a table in an audit schema
   - [ ] Stops dbt from deleting failed models
   - [ ] Retries failing tests
   > It keeps the evidence, so you can investigate after the data has changed.

3. With `warn_if: ">0"` and `error_if: ">10"`, a relationships test finds 3 orphans. What happens?
   - [ ] The build fails
   - [x] The test warns and the build continues
   - [ ] Nothing is reported
   > 3 is over the warn threshold but under the error threshold.

4. Which is the right way to remove a duplicated customer?
   - [ ] `delete` the extra row from raw.customers
   - [x] Deduplicate in the staging model, on the key
   - [ ] Add `distinct` to customer_orders
   > Fix it at the first model that reads the raw data, so every downstream model is right, and the next load is handled too.
