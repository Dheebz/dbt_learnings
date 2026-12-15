# Activity: Put dbt_project.yml to work

## Objective

Make `dbt_project.yml` enforce and describe how ShopFlow's project works: a supported dbt version
range, a project flag, an owner on every model, and a tag for each layer.

## Instructions

Edit `workspace/shopflow/dbt_project.yml`:

1. **Version guard.** At the top level, allow dbt 1.12 and refuse 2.x:

   ```yaml
   require-dbt-version: [">=1.12.0", "<2.0.0"]
   ```

2. **A project flag.** Add a top-level `flags:` mapping that sets
   `send_anonymous_usage_stats: false`.
3. **An owner for everything.** Directly under `models: shopflow:`, set `+meta` so that every
   model's `meta` has `owner: analytics`.
4. **Layer tags.** Give everything in `staging/` the tag `staging` and everything in `marts/`
   the tag `marts`.
5. Parse, and read the output carefully. There must be **no** "unused configuration paths"
   warning:

   ```bash
   dbt parse
   ```

6. Use your new tags as selectors:

   ```bash
   dbt ls --select tag:marts
   dbt ls --select tag:staging
   ```

## Files

- `workspace/shopflow/dbt_project.yml`

## Expected outcome

- `dbt ls --select tag:marts` → `customer_orders`, `orders_per_day`, `revenue_by_status`.
- `dbt ls --select tag:staging` → the five `stg_` models.
- `dbt parse` prints no warnings.

## Validation

- **Run checks** reads your YAML (for the kebab-case keys and flags), then asks dbt for every
  model's **resolved** `meta` and `tags`, and makes sure no config path is unused.
- **Submit** selects `tag:marts` on a fresh copy and builds the whole project.
