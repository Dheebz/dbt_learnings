# Activity: A properties file per folder

## Objective

Describe all eight ShopFlow models in per-folder properties files, and give
`revenue_by_status` its own tag and owner, from YAML, without touching its SQL.

## Instructions

1. Finish `workspace/shopflow/models/staging/_staging__models.yml` (the starter has
   `stg_customers`): add an entry with a `description` for every other staging model. Say what one
   row is and what staging did to the data.
2. Create `workspace/shopflow/models/marts/_marts__models.yml` describing `customer_orders`,
   `orders_per_day` and `revenue_by_status`.
3. On `revenue_by_status`, add a `config:` that:
   - tags it `finance` (it should keep its `marts` tag from the folder too);
   - sets `meta.owner` to `finance-analytics` (every other model stays `analytics`).
4. Parse and read the output. There must be no "Did not find matching node" warning:

   ```bash
   dbt parse
   dbt ls --select tag:finance
   ```

## Files

- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/marts/_marts__models.yml` (new)

## Expected outcome

- All eight models have a description that comes from their own folder's file.
- `revenue_by_status`: tags `marts` + `finance`, `meta.owner: finance-analytics`.
- `dbt ls --select tag:finance` → just `revenue_by_status`.

## Validation

- **Run checks** asks dbt where each model's properties came from (`patch_path`), checks
  descriptions, resolved tags and meta, and fails on any unmatched properties entry.
- **Submit** selects `tag:finance` on a fresh copy and builds the project.
