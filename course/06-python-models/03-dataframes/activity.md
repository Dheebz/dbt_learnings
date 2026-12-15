# Activity: How often do customers come back?

## Objective

Marketing wants to time reminder emails. For every customer who has ordered at least twice, find
the **median number of days between their orders**.

## Instructions

1. Create `models/marts/customer_order_cadence.py`:
   - read `stg_orders` as a DataFrame, sorted by `customer_id`, `order_date` and `order_id`;
   - add `days_since_previous`: `groupby("customer_id")["order_date"].diff().dt.days`;
   - aggregate per customer: `number_of_orders`, `first_order_date`, `last_order_date`,
     `median_days_between_orders`;
   - keep customers with **2 or more** orders.
2. Build it and look at the column types:

   ```bash
   dbt build --select +customer_order_cadence
   dbt show --inline "select column_name, data_type from information_schema.columns where table_name = 'customer_order_cadence'"
   ```

   The dates are `TIMESTAMP`. Convert them with `.dt.date` before returning, and build again.
3. In `_marts__models.yml`, describe the model and its columns, and test `customer_id` with
   `unique` and `not_null`.
4. Compare with SQL. Is your answer the same as this?

   ```sql
   with gaps as (
       select customer_id,
              date_diff('day', lag(order_date) over (partition by customer_id order by order_date, order_id), order_date) as gap
       from {{ ref('stg_orders') }}
   )
   select customer_id, median(gap) from gaps group by 1 having count(*) >= 2 order by 1
   ```

## Files

- `workspace/shopflow/models/marts/customer_order_cadence.py` (new)
- `workspace/shopflow/models/marts/_marts__models.yml`

## Expected outcome

| column | type |
|---|---|
| customer_id | INTEGER |
| number_of_orders | BIGINT |
| first_order_date | DATE |
| last_order_date | DATE |
| median_days_between_orders | DOUBLE |

The first row is customer 1: 5 orders, from 2025-06-09 to 2025-07-29, median gap 11 days.

## Validation

- **Run checks**: a Python model built from `stg_orders`, documented, with `customer_id` tested.
- **Submit**: the columns and types above, in that order, and the same rows as the SQL calculation.
