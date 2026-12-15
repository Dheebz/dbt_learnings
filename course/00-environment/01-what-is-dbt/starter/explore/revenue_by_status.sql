-- Lesson 0.1: successful revenue per order status, straight from the raw tables.
--
-- Return exactly three columns: status (lowercased), orders, revenue (dollars).
-- Only count payments whose status is 'success'. Sort by revenue, highest first.

select
    -- your columns here
from raw.orders as o
-- join raw.payments here
