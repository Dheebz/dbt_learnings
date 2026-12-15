# Activity: Your first staging model

## Objective

Create **`stg_customers`**, the cleaned version of `source('shop', 'customers')`, that every
customer-related model in ShopFlow will build on.

## Your mission

Edit `workspace/shopflow/models/staging/stg_customers.sql` (starter provided) so that it:

- reads from the `shop.customers` source (not `raw.customers`)
- renames `id` → **`customer_id`**
- normalises the email: **lowercased and trimmed**, still called `email`
- casts `signup_date` to a **date** named **`signed_up_on`**
- outputs exactly these columns, in order:
  `customer_id, first_name, last_name, email, signed_up_on, country_code`
- keeps **every** customer row (no filters)

## Your terminal

```bash
dbt compile --select stg_customers     # see what source() became
dbt run --select stg_customers
dbt show --select stg_customers --limit 10
```

## Expected outcome

A view `main.stg_customers` with 120 rows and clean emails. Compare with
`explore/dirty_emails.sql` from lesson 0.2: those messy emails are all fixed here.

## Validation

- **Run checks**: the model exists, reads from the right source (and nothing else), and
  doesn't hard-code `raw.`.
- **Submit**: builds it on a fresh warehouse and checks the columns, the row count, that
  every email is lowercase and trimmed, and that `signed_up_on` is a real `DATE`.
