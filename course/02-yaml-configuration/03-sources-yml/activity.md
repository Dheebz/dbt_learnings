# Activity: Document and tag the raw tables

## Objective

Turn `_sources.yml` into a real contract with the data's owners: who owns it, which table holds
personal data, and what each raw column of `customers`, `orders` and `payments` means.

## Instructions

Edit `workspace/shopflow/models/staging/_sources.yml`:

1. On the `shop` source, add a `config:` with:
   - `tags: ["shop"]`
   - `meta:` → `owner: platform-team`
2. Tag the **customers** table (only that one) with `pii`.
3. Under `customers`, `orders` and `payments`, add `columns:` documenting **every** raw column with
   a `description`. Look them up first:

   ```bash
   mise run lab:sql
   describe raw.customers;  describe raw.orders;  describe raw.payments;
   ```

   Say what's surprising about each: cents, text dates, mixed-case statuses, which table a key
   joins to.
4. Flag `first_name`, `last_name` and `email` on customers with column meta
   `contains_pii: true` (a boolean), and no other columns.
5. Check what dbt understood:

   ```bash
   dbt ls --resource-type source --select tag:pii    # just customers
   dbt ls --resource-type source --select tag:shop   # all five
   ```

## Files

- `workspace/shopflow/models/staging/_sources.yml`

## Expected outcome

- All five shop tables are tagged `shop` and owned by `platform-team`.
- `tag:pii` selects exactly `source:shopflow.shop.customers`.
- 17 raw columns are documented, and every one of them really exists.

## Validation

- **Run checks** reads dbt's parsed sources: tags, meta, column descriptions and PII flags, and
  rejects documented columns that aren't in the raw table (staging names, typos).
- **Submit** compares your documented columns to the real `information_schema` of a freshly loaded
  warehouse, and builds the project.
