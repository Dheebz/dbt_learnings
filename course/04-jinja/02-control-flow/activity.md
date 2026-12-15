# Activity: Pivot payments by method

## Objective

Build `order_payments`: one row per paid order, with the amount paid by **each payment method**,
the total, and the method that paid the most. Every per-method piece of SQL must be **generated
from one list**.

## Instructions

1. Start the lesson. The starter adds `models/marts/order_payments.sql`, with the list in a
   `{% set %}` and **one** method written by hand.
2. Replace the hand-written column with a `{% for %}` loop that produces
   `card_amount`, `paypal_amount`, `gift_card_amount` and `bank_transfer_amount`. Compile and read:

   ```bash
   dbt compile --select order_payments
   cat target/compiled/shopflow/models/marts/order_payments.sql
   ```

3. Add a `final` CTE with **`main_payment_method`**: the method whose amount is the largest. Use a
   `case` whose `when` lines come from a loop, and a `greatest(...)` whose arguments come from
   another loop, with `{% if not loop.last %}` placing the commas.
4. In `_marts__models.yml`, describe `order_payments`, give `order_id` `unique` + `not_null`, and
   give `main_payment_method` an `accepted_values` test.
5. Build it:

   ```bash
   dbt build --select order_payments
   ```

## Files

- `workspace/shopflow/models/marts/order_payments.sql`
- `workspace/shopflow/models/marts/_marts__models.yml`

## Expected outcome

| order_id | card_amount | paypal_amount | gift_card_amount | bank_transfer_amount | total_amount | main_payment_method |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 596 | 0 | 596 | gift_card |
| 3 | 278 | 0 | 10 | 0 | 288 | card |

## Validation

- **Run checks**: a `for` loop over `payment_methods` (and no method written by hand), an `if` with
  `loop.last`, a compiled SQL with all four columns, and the tests.
- **Submit**: the exact column list, one row per paid order, and every method's total matching
  the raw payments.
