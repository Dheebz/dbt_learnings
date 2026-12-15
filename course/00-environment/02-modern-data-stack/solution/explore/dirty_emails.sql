select
    id as customer_id,
    email as raw_email,
    lower(trim(email)) as clean_email
from raw.customers
where email <> lower(trim(email))
order by customer_id
