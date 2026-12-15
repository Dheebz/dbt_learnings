# Activity: Build only what's new

## Objective

Give the team two named selections: everything built from personal data, and everything downstream
of new data. Then use the second one after a load.

## Instructions

1. Create `selectors.yml` next to `dbt_project.yml`, with two selectors, each with a description:
   - `pii_downstream`: `method: tag`, `value: pii`, `children: true`.
   - `fresh_sources`: `method: source_status`, `value: fresher`, `children: true`.
2. Check the first:

   ```bash
   dbt ls --selector pii_downstream --resource-type model
   dbt ls --select tag:pii+ --resource-type model      # the same list
   ```

3. Build everything, check freshness, and keep the results as "the last run":

   ```bash
   dbt build
   dbt source freshness
   mkdir -p last_run && cp target/sources.json last_run/
   ```

4. New payments arrive (a declined card, so totals don't change). In `mise run lab:sql`:

   ```sql
   insert into raw.payments
   select max(id) + 1, 1, 'card', 'failed', 100, now() at time zone 'UTC' from raw.payments;
   ```

5. Find out what's fresher, and build only that:

   ```bash
   dbt source freshness
   dbt ls --selector fresh_sources --state last_run --resource-type model
   dbt build --selector fresh_sources --state last_run
   ```

   Why aren't `stg_orders` and `product_sales` in the list?

> Afterwards, `mise run lab:load` restores the original data. Add `last_run/` to `.gitignore`.

## Files

- `workspace/shopflow/selectors.yml` (new)

## Expected outcome

```
customer_orders
order_payments
revenue_by_country
revenue_by_status
stg_payments
top_customers
```

## Validation

- **Run checks**: both selectors exist and are described. pii_downstream selects the same models as
  `tag:pii+`, and fresh_sources uses `source_status`, `fresher` and `children: true`.
- **Submit**: a full build and freshness run, saved as the last run. The grader then inserts a
  payment, and fresh_sources must select exactly what's downstream of `raw.payments`, and build.
