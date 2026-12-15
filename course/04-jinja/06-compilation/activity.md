# Activity: Fix a teammate's top_customers model

## Objective

A teammate wrote `top_customers`: the ten highest-lifetime-value customers in one country, with
a column for **every payment method found in the data**, which a macro called `column_values`
discovers at compile time. It doesn't work: first dbt can't even parse the project, and after that
it compiles to the wrong SQL.

Fix it by **reading what dbt rendered**, until `top_customers`:

- parses and compiles;
- depends only on the four models it really reads;
- filters on the string `'GB'` (from `var('focus_country', 'GB')`);
- compiles to a clean `final` CTE, with no blank, indented lines left by the loop;
- returns the ten GB customers with the highest lifetime value.

## Instructions

1. Start the lesson: you get `macros/column_values.sql`, `models/marts/top_customers.sql` and
   `models/marts/_top_customers.yml`.
2. `dbt parse`, then fix, then repeat. There are **four** problems, each found at a different step:

   ```bash
   dbt parse
   dbt compile --select top_customers
   cat target/compiled/shopflow/models/marts/top_customers.sql
   dbt build --select top_customers
   ```

3. When it works, try what it can do:

   ```bash
   dbt run --select top_customers --vars '{focus_country: SE}'
   dbt show --select top_customers
   ```

## Files

- `workspace/shopflow/macros/column_values.sql`
- `workspace/shopflow/models/marts/top_customers.sql`

## Expected outcome

| customer_id | first_name | last_name | country_code | lifetime_value | bank_transfer_amount | card_amount | gift_card_amount | paypal_amount | number_of_orders |
|---|---|---|---|---|---|---|---|---|---|
| … ten GB customers, highest lifetime_value first … | | | GB | | | | | | |

## Validation

- **Run checks**: the project parses (with `execute` checked in the macro), `top_customers`' exact
  parents, `country_code = 'GB'` in the compiled SQL, and a `final` CTE free of whitespace-only lines.
- **Submit**: the right ten customers on a fresh warehouse, a `--vars focus_country: SE` run, and
  finally a brand-new `apple_pay` payment, which must produce an `apple_pay_amount` column with
  no code change.
