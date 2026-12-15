# Activity: A countries lookup, loaded as a seed

## Objective

Finance maintains a small list of the countries ShopFlow sells to, with their VAT rates. Load it as
a **seed**, with the right types, and put it to work: check every customer's country against it,
and report revenue by country, VAT included and excluded.

## Instructions

1. Start the lesson. You get `seeds/countries.csv` (10 countries, including **Norway** and
   **Austria**, launching soon). Load it and look at what dbt guessed:

   ```bash
   dbt seed
   dbt show --inline "select country_code, iso_numeric, vat_rate, typeof(iso_numeric) as t1, typeof(vat_rate) as t2 from {{ ref('countries') }}"
   ```

   What happened to Austria's `040`?
2. Create `seeds/_seeds.yml`: describe the seed and its columns, set `column_types` (`iso_numeric`
   as text, `vat_rate` as `decimal(4,3)`), and test `country_code` with `unique` and `not_null`.
   Reload with `dbt seed --full-refresh`.
3. In `_staging__models.yml`, add a `relationships` test from `stg_customers.country_code` to
   `ref('countries')`.
4. Create `models/marts/revenue_by_country.sql`, one row **per country in the seed**: `country_code`,
   `country_name`, `region`, `customers`, `orders`, `revenue` (sum of `lifetime_value`) and
   `revenue_ex_vat` (revenue / (1 + vat_rate), as `decimal(12, 2)`). Countries with no customers get
   zeros.
5. Describe it in `_marts__models.yml` (test `country_code`), then build:

   ```bash
   dbt build
   ```

## Files

- `workspace/shopflow/seeds/_seeds.yml` (new)
- `workspace/shopflow/models/staging/_staging__models.yml`
- `workspace/shopflow/models/marts/revenue_by_country.sql` (new), `_marts__models.yml`

## Expected outcome

| country_code | country_name | region | customers | orders | revenue | revenue_ex_vat |
|---|---|---|---|---|---|---|
| GB | United Kingdom | Europe | 13 | … | … | revenue / 1.20 |
| NO | Norway | Europe | 0 | 0 | 0 | 0 |

## Validation

- **Run checks**: the seed's `column_types`, its docs and key tests, the `relationships` test, and
  `revenue_by_country`'s dependency on the seed.
- **Submit**: a clean `dbt build` on a fresh warehouse; Austria's code is `'040'` and VAT is
  `DECIMAL(4,3)`; ten countries, with Norway and Austria at zero and revenue matching
  `customer_orders`. Then a customer from country `XX` must fail your `relationships` test.
