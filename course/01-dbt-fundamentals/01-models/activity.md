# Activity: Promote a query to a model

## Objective

Turn your ad-hoc `explore/revenue_by_status.sql` from lesson 0.1 into a proper dbt model,
`revenue_by_status`, structured with import, logical and final CTEs.

## Instructions

1. Create `workspace/shopflow/models/revenue_by_status.sql`.
2. Structure it as CTEs:
   - **import CTEs** `orders` and `payments`: `select * from raw.orders` / `raw.payments`
   - a **logical CTE** `successful_payments`: only payments with `status = 'success'`
   - a **`final`** CTE producing `status` (lowercased), `orders`, `revenue` (dollars)
   - end with `select * from final` (ordering by revenue is fine)
3. Preview before you build:

   ```bash
   dbt show --select revenue_by_status
   ```

   Try changing the last line to `select * from successful_payments` and showing it again.
   Then change it back.
4. Build it:

   ```bash
   dbt run --select revenue_by_status
   ```

## Expected outcome

The same four rows you got in lesson 0.1, now from a view called `main.revenue_by_status`.
Yes, it still hard-codes `raw.orders`. You'll fix that in lesson 1.4.

## Validation

- **Run checks**: dbt finds the model, it's structured as CTEs (including `successful_payments`
  and `final`), and you've built it in your warehouse.
- **Submit**: builds it on a fresh warehouse and compares every row with the lesson 0.1 answer.
