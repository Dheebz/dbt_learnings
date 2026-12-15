-- Every order that has moved past 'placed' must be paid in full:
-- its successful payments add up to the value of its items.
-- A test passes when it returns no rows, so: return the orders where that isn't true.
--
-- TODO:
--   1. total each order's items        (stg_order_items: quantity * unit_price)
--   2. total each order's SUCCESSFUL payments (stg_payments)
--   3. select the non-placed orders (stg_orders) where the two totals differ by a cent or more
select 1 as todo where false
