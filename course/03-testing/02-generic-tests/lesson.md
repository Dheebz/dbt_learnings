# Lesson 3.2: Generic tests

## Learning objectives

- The four built-in **generic tests**, and how a generic test is reused with arguments.
- Testing the **grain** of every model with `unique` and `not_null`.
- **Test configs** (`severity`, `where`, `warn_if`/`error_if`, `store_failures`) and when to
  use each one.

## The concept

A **generic test** is a parameterised query: written once, applied to any column of any model.
dbt Core ships four:

| Test | Fails when… | Arguments |
|---|---|---|
| `unique` | a value appears more than once | none |
| `not_null` | a value is null | none |
| `accepted_values` | a value isn't in a list (lesson 3.3) | `values` |
| `relationships` | a value has no match in another model (lesson 3.4) | `to`, `field` |

Packages add hundreds more (`dbt_utils.unique_combination_of_columns`, `dbt_expectations.…`),
and in lesson 3.5 you'll write your own.

## Why it matters

The cheapest, most valuable test coverage is **the grain of every model**: the column that one
row is "one of". If the grain is wrong, every count, sum and join built on the model is wrong too.
And grain bugs **propagate**: one duplicated product in `raw.products` becomes a duplicate in
`stg_products`, then a duplicate row in `product_sales`.

## How it works

### Arguments

Tests without arguments are bare names. Tests with arguments are mappings. Since dbt 1.10 the
arguments go under `arguments:`:

```yaml
data_tests:
  - unique                                  # bare name
  - accepted_values:                        # mapping
      arguments:
        values: ["placed", "shipped"]
```

(Arguments written directly under the test name still work, with a deprecation warning.)

### Configs

Every test also accepts a `config:`. These four solve real problems:

```yaml
- name: first_order_date
  data_tests:
    - not_null:
        config:
          where: "number_of_orders > 0"   # only test the rows this rule applies to
- name: country_code
  data_tests:
    - not_null:
        config:
          severity: warn                  # report it, but don't fail the build
```

| config | what it does | use it when |
|---|---|---|
| `where` | filters the model before testing | the rule has a **legitimate exception** |
| `severity: warn` | a failure becomes a `WARN`; the build still succeeds | the problem needs attention but shouldn't stop production |
| `warn_if` / `error_if` | thresholds on the failure count, e.g. `error_if: ">10"` | a few bad rows are tolerable, but many aren't |
| `store_failures: true` | saves the failing rows to a table in the warehouse | you'll want to inspect failures later (lesson 3.6) |

You can set these for a whole folder in `dbt_project.yml` too:

```yaml
data_tests:
  shopflow:
    +severity: warn      # e.g. every test in the project
```

### `where` is not a fudge

`customer_orders.first_order_date` is null for the two customers who have never ordered. That's
**correct**, so a plain `not_null` fails on good data. The fix isn't to drop the test, it's to
state the rule precisely: *"every customer **who has ordered** has a first order date"*.

### Severity: errors vs warnings

```text
Done. PASS=31 WARN=1 ERROR=0 SKIP=0 TOTAL=32
```

A `WARN` doesn't stop `dbt build` or skip anything downstream, and the exit code is 0. Use it
deliberately: a warning nobody reads is a test nobody has.

## Common mistakes

- **Testing columns instead of the grain.** `unique` on `email` is a business rule; `unique` on
  the key is the foundation. Do the foundation first.
- **The grain of an aggregate**: `orders_per_day` is one row per `order_date`, so test *that*.
- **Turning everything to `warn`** to get a green build. Warnings are for things you will
  actually follow up.
- **Dropping a test that fails on good data**, instead of encoding the exception with `where`.

## Key takeaways

- Four built-in generic tests: `unique`, `not_null`, `accepted_values`, `relationships`.
- Test every model's grain with `unique` + `not_null`. It's the highest-value coverage.
- Arguments go under `arguments:`, configs under `config:`.
- `where` for real exceptions, `severity`/thresholds for "tell me, don't stop me".

## Knowledge check

1. A not_null test fails on clean data because nulls are legitimate for some rows. What's the best fix?
   - [ ] Delete the test
   - [ ] Set severity: warn
   - [x] Add `where:` so the test covers only the rows the rule applies to
   > The rule is real, just narrower. `where` states it precisely, so the test still catches real nulls.

2. A test has `severity: warn` and finds 3 bad rows during `dbt build`. What happens?
   - [ ] The build fails
   - [x] It's reported as WARN, and the build continues and succeeds
   - [ ] Downstream models are skipped
   > Warnings are reported but don't fail the build or skip anything.

3. What is the grain of orders_per_day?
   - [ ] order_id
   - [x] order_date
   - [ ] number_of_orders
   > One row per day, so order_date must be unique and not null.
