# Activity: Find the mess staging will fix

## Objective

Before you can clean data, you have to *see* what's wrong with it. Write a query that finds
every ShopFlow customer whose email is **not** already in a clean, canonical form.

## Instructions

1. Open `workspace/explore/dirty_emails.sql` (the starter is there).
2. A clean email is **lowercase with no leading or trailing spaces**. Return every customer
   whose raw `email` differs from its clean form, with exactly these columns:

   | column | meaning |
   |---|---|
   | `customer_id` | `raw.customers.id`, renamed |
   | `raw_email` | the email exactly as it was loaded |
   | `clean_email` | the email trimmed and lowercased |

3. Order the result by `customer_id`.
4. Try it in `mise run lab:sql`. How many of the 120 customers have a dirty email?

## Expected outcome

A few dozen rows: emails like `Noah.Smith1@Example.Com`, `CHLOE...` and `'  ava...@mail.test '`.
That's roughly a third of the customers. In Module 1, the `stg_customers` model will apply
exactly this `clean_email` expression, so every downstream model gets clean emails for free.

## Validation

**Submit** runs your query on a fresh warehouse and compares it with the expected set of
customers: no missing rows, no extra rows, correct clean values.
