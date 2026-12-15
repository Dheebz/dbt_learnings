# Activity: A pivot macro, used twice

## Objective

You've written the pivot pattern once in `order_payments`. A second pivot is needed: **orders per
day by status**. Rather than copy the loop, extract the pattern into a macro, `pivot_sum`, and use
it for both.

## Instructions

1. Write `workspace/shopflow/macros/pivot_sum.sql` (the starter has the signature and docs):
   `pivot_sum(column, values, then_value=1, suffix='')` returns one
   `sum(case when <column> = '<value>' then <then_value> else 0 end) as <value><suffix>` per value,
   comma-separated, **with no trailing comma**. Test it:

   ```bash
   dbt compile --inline "select {{ pivot_sum('status', ['placed', 'shipped'], suffix='_orders') }} from x"
   ```

2. Document it in `macros/_macros.yml`, with all four arguments.
3. Refactor `order_payments` to use it. The columns and numbers must not change.
4. Add a project variable `order_statuses` with all six statuses (`placed`, `shipped`,
   `completed`, `returned`, `cancelled`, `refunded`).
5. Finish `models/marts/daily_order_statuses.sql` (from the starter) so it has one
   `<status>_orders` column per status, via `pivot_sum` and `var('order_statuses')`, before
   `total_orders`.
6. Describe `daily_order_statuses` in `_marts__models.yml`, test its grain, and build:

   ```bash
   dbt build
   ```

## Files

- `workspace/shopflow/macros/pivot_sum.sql`, `macros/_macros.yml`
- `workspace/shopflow/models/marts/order_payments.sql`
- `workspace/shopflow/models/marts/daily_order_statuses.sql`, `_marts__models.yml`
- `workspace/shopflow/dbt_project.yml`

## Expected outcome

| order_date | placed_orders | shipped_orders | completed_orders | returned_orders | cancelled_orders | refunded_orders | total_orders |
|---|---|---|---|---|---|---|---|
| 2025-01-10 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2025-01-23 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |

## Validation

- **Run checks**: the macro's signature and docs, its exact compiled output (and no trailing comma),
  both models calling it, the new var, and the grain tests.
- **Submit**: `order_payments`' columns are unchanged; every day's status counts add up to
  `total_orders`, and the totals match the raw orders.
