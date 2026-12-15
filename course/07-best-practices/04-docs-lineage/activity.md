# Activity: Who uses the marts?

## Objective

Two things outside dbt depend on ShopFlow's marts: the finance team's revenue dashboard and marketing's
reminder emails. Put them in the DAG.

## Instructions

1. Create `models/marts/_exposures.yml` with two exposures. Give each a `label`, `description`, `maturity`
   and an `owner` with a `name` and `email`:
   - `revenue_dashboard`: `type: dashboard`, `maturity: high`, depends on `revenue_by_status`,
     `revenue_by_country` and `payment_method_share`;
   - `reminder_emails`: `type: application`, `maturity: medium`, depends on `customer_segments` and
     `customer_order_cadence`.
2. Explore the lineage from the command line:

   ```bash
   dbt ls --select +exposure:revenue_dashboard --resource-type model
   dbt ls --select stg_payments+ --resource-type exposure
   dbt ls --select stg_products+ --resource-type exposure
   ```

   Which exposures would a change to `stg_payments` affect? And to `stg_products`?
3. Build exactly what the dashboard needs:

   ```bash
   dbt build --select +exposure:revenue_dashboard
   ```

4. Generate the docs and look around:

   ```bash
   dbt docs generate
   dbt docs serve --port 8081
   ```

   Open `revenue_dashboard`, then its lineage graph. Find `int_orders`: where does it get its data, and
   what uses it?

## Files

- `workspace/shopflow/models/marts/_exposures.yml` (new)

## Expected outcome

`dbt ls --select stg_payments+ --resource-type exposure` lists both exposures, and the docs site shows them
at the end of the lineage graph.

## Validation

- **Run checks**: both exposures exist with the right types and models, a description, an owner email and
  a maturity.
- **Submit**: `dbt build --select +exposure:revenue_dashboard` builds the models the dashboard depends on
  (and not `product_sales` or `customer_segments`). Then `dbt docs generate` puts every model in the catalog.
