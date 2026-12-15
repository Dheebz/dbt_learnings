-- Lesson 0.2: which customers have an email that isn't clean (lowercase, trimmed)?
--
-- Columns: customer_id, raw_email, clean_email. Order by customer_id.

select
    id as customer_id
from raw.customers
