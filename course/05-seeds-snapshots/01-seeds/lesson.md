# Lesson 5.1: Seeds, loading CSV data

## Learning objectives

- What a **seed** is, and what it is (and isn't) for.
- How to load a CSV with `dbt seed`, with **explicit column types** instead of guesses.
- How to document and test a seed, and use it with `ref()`.

## The concept

A **seed** is a CSV file in your project's `seeds/` folder that dbt loads into the warehouse as a
table:

```text
seeds/countries.csv   ──dbt seed──▶   main.countries   ◀── {{ ref('countries') }}
```

It's versioned with your code, reviewed in pull requests, and referenced exactly like a model, with
`ref()`, so it appears in the DAG and the docs.

## Why it matters

Every project has small, slowly changing **reference data** that no source system owns:

- country names, regions and VAT rates;
- a mapping of messy source values to clean categories;
- a list of test accounts to exclude, or employee emails to filter out.

Hard-coding these in `case when` statements scatters them across models. Putting them in a
spreadsheet nobody can find is worse. A seed puts them in **one reviewed file** that any model can join to.

### What seeds are *not* for

Seeds aren't a data-loading tool. Large data, frequently changing data, or anything another
system produces belongs in a **source**, loaded by your EL tool. Rough rule: if a human edits
it, and it's small (hundreds or a few thousand rows), seed it.

## How it works

### Loading

```bash
dbt seed                         # load every CSV in seeds/
dbt seed --select countries      # just one
dbt seed --full-refresh          # drop and recreate (needed after changing columns or types)
dbt build                        # seeds are part of build too, in DAG order
```

### Type inference, and why to override it

dbt infers each column's type from its values, and it can guess wrong:

| CSV value | Inferred | What you meant |
|---|---|---|
| `040` (Austria's ISO code) | integer `40` | the text `040` |
| `0.20` (VAT) | `DOUBLE` | an exact `decimal` |
| `00123` (a postcode or product code) | `123` | text |
| `2025-01-01` | `DATE` | usually right |

Set the types explicitly in the seed's properties:

```yaml
# seeds/_seeds.yml
seeds:
  - name: countries
    config:
      column_types:
        iso_numeric: varchar
        vat_rate: decimal(4,3)
```

Other seed configs: `delimiter` (for `;`-separated files), `quote_columns`, `schema`, `enabled`.
They can also be set for every seed in `dbt_project.yml` under `seeds: shopflow:`.

### Documenting and testing

Seeds take the same properties as models: `description`, `columns`, and `data_tests`. A
hand-edited file needs tests even more than generated data does: one duplicated row and every
join to it fans out.

### Seeds as a contract

A seed can also be the **list of allowed values** for a column elsewhere:

```yaml
- name: country_code          # in stg_customers
  data_tests:
    - relationships:
        arguments:
          to: ref('countries')
          field: country_code
```

The day a customer signs up from a country finance hasn't set up, the build tells you.

### Start from the lookup

To report on *every* country, including new ones with no customers yet, start the query **from the
seed** and `left join` the facts onto it.

## Common mistakes

- **Trusting inferred types**: lost leading zeros, float money, IDs as integers.
- **Changing types without `--full-refresh`**: the existing table keeps its old types.
- **Seeding big or frequently changing data**: slow, noisy diffs. That's a source.
- **Secrets or personal data in a seed**: it's committed to Git.
- **Untested seeds**: a duplicated key in a lookup table duplicates rows in every join.

## Key takeaways

- A seed is a versioned CSV loaded with `dbt seed` (or `build`) and used with `ref()`.
- For small, human-maintained reference data, not for loading real data.
- Set `column_types` explicitly, and `--full-refresh` after changing them.
- Document and test seeds; they make good `relationships` targets.

## Knowledge check

1. Which of these belongs in a seed?
   - [ ] The 2 million rows of last year's web events
   - [x] A 12-row mapping of country codes to sales regions
   - [ ] The production orders table
   > Seeds are for small, human-maintained reference data. Bulk data is a source.

2. A seed column holds codes like `007`. What does dbt load without configuration?
   - [ ] The text `007`
   - [x] Probably the integer `7`
   - [ ] An error
   > Types are inferred, so set `column_types: {code: varchar}` to keep the zeros.

3. How do models read a seed?
   - [ ] `{{ source('seeds', 'countries') }}`
   - [x] `{{ ref('countries') }}`
   - [ ] `from seeds.countries`
   > Seeds are nodes in your project, referenced with ref() like models.
