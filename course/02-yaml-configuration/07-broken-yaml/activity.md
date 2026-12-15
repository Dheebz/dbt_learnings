# Activity: Fix a teammate's product_sales properties

## Objective

A teammate opened a pull request with a new mart, `product_sales`. The SQL is fine. Its properties
file, `_product_sales.yml`, is not: dbt can't even parse the project any more. Fix it until
`product_sales` **parses, builds, and is configured as intended**:

- materialised as a **table**;
- tagged **`finance`** (as well as the folder's `marts` tag);
- described by the **`product_sales` doc block** (already in `_product_sales.md`);
- every column documented, with the descriptions it already has.

## Instructions

1. Start the lesson. The starter adds `models/marts/product_sales.sql`, `_product_sales.md` and the
   broken `_product_sales.yml`.
2. Confirm it's broken (the whole project is broken now, not just this model):

   ```bash
   dbt parse
   ```

3. Fix **one error at a time**. Read the line and column, fix, and run `dbt parse` again. Expect
   several syntax errors in a row, then a shape error.
4. When it parses, read the **warnings**. Then build it:

   ```bash
   dbt build --select product_sales
   ```

5. When it builds, **verify the intent**, not just the exit code:

   ```bash
   dbt ls --select tag:finance          # product_sales should be here
   dbt show --inline "select table_name, table_type from information_schema.tables where table_name = 'product_sales'"
   ```

There are **seven** problems in the file. Keep the descriptions' text as it is: quote it rather
than rewording it.

## Files

- `workspace/shopflow/models/marts/_product_sales.yml`

## Expected outcome

- `dbt parse` is clean: no errors, no warnings.
- `product_sales` is a `BASE TABLE` with 20 rows, tagged `finance` and `marts`.
- Its description and column docs appear in `dbt docs generate`.

## Validation

- **Run checks** walks the same path you did: tabs, YAML syntax, dbt's schema, dangling names,
  then the resolved description, columns, materialisation and tags.
- **Submit** builds the whole project on a fresh warehouse and checks that `product_sales` is a real
  table whose numbers match the raw data.
