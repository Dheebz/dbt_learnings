# Activity: Build a mart with ref()

## Objective

Build **`customer_orders`**: one row per customer with their order history and lifetime
value, built entirely on staging models with `ref()`.

## Instructions

1. Complete `workspace/shopflow/models/marts/customer_orders.sql` (starter provided).
   Import `stg_customers`, `stg_orders` and `stg_payments` with `ref()`, then output, per customer:

   | column | meaning |
   |---|---|
   | `customer_id`, `first_name`, `last_name`, `email` | from stg_customers |
   | `first_order_date` | their earliest `order_date` (null if no orders) |
   | `most_recent_order_date` | their latest `order_date` (null if no orders) |
   | `number_of_orders` | how many orders, **0** if none |
   | `lifetime_value` | sum of their **successful** payments (dollars), **0** if none |

   **Every** customer must appear, including ones who never ordered.
2. Explore the graph and the compiled SQL:

   ```bash
   dbt ls --select +customer_orders
   dbt compile --select customer_orders
   ```

3. Build it and its parents, then preview:

   ```bash
   dbt run --select +customer_orders
   dbt show --select customer_orders
   ```

## Expected outcome

120 rows, one per customer. The customers who never ordered have `number_of_orders = 0`
and `lifetime_value = 0`.

## Validation

- **Run checks**: dbt's manifest shows `customer_orders` depending on exactly the three staging
  models, and the compiled SQL references their relations.
- **Submit**: builds `+customer_orders` on a fresh warehouse and checks columns, one row per
  customer, and order counts and lifetime values per customer against an independent calculation.
