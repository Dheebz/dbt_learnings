# Activity: Bad-data drill

## Objective

It's Monday morning and the overnight load went badly. Load the **bad** dataset, find out
everything that broke, and give each failure the right response, so that ShopFlow:

- builds on the bad load with **no errors** and exactly **one deliberate warning**;
- keeps the evidence of that warning in the warehouse;
- still builds **perfectly** on clean data;
- has **lost no tests** along the way.

## Instructions

1. Load the bad day and build:

   ```bash
   mise run lab:load --dataset bad
   dbt build
   ```

   Write down every `FAIL` and every `SKIP`.
2. Turn on `store_failures` for every test (in `dbt_project.yml`), build again, and look at the
   failing rows in `main_dbt_test__audit`. Use `dbt show` to dig into the models.
3. For each failure, decide which kind it is: **your bug**, a **legitimate change**, or a **known
   upstream problem**. Some facts from the business:
   - the EL tool sometimes re-syncs a customer and lands the same row twice;
   - the app shipped refunds in December, with a new order status;
   - the app deletes customers but keeps their orders. The app team knows (ticket APP-412). A few
     orphans are expected, but more than 10 means something is badly wrong.
4. Respond to each:
   - fix `stg_customers` so it returns one row per customer;
   - accept the new status in the test **and** in the `order_status` doc block;
   - make the orphan check warn on any orphan and **error above 10**.
5. On the bad data, `dbt build` must end with `ERROR=0` and `WARN=1`. Then go back to the clean
   data and build again, which must give `ERROR=0` and `WARN=0`:

   ```bash
   mise run lab:load
   dbt build
   ```

## Files

- `workspace/shopflow/models/staging/stg_customers.sql`
- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/_docs.md`
- `workspace/shopflow/dbt_project.yml`

## Expected outcome

| data | dbt build |
|---|---|
| bad | `PASS=… WARN=1 ERROR=0 SKIP=0` (the orphan, stored in the audit schema) |
| clean | `PASS=… WARN=0 ERROR=0 SKIP=0` |

## Validation

- **Run checks**: no test deleted, `stg_customers` deduplicates, `refunded` is accepted and
  documented, the orphan test keeps severity `error` with `warn_if`/`error_if` thresholds, and
  failures are stored.
- **Submit** grades on the **bad** dataset: no failures, exactly the one expected warning, customer 42
  counted once, the refund visible in `revenue_by_status`, and the orphan stored in its failures table.
  Then it reloads the clean data and builds again, expecting no warnings at all.
