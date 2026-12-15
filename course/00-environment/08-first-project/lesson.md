# Lesson 0.8: Your first dbt project

## Learning objectives

- What happens when you run `dbt run`: compile → wrap → execute.
- How to read dbt's output, and where compiled SQL lands in `target/`.
- How to confirm a model was built, in the warehouse itself.

## The concept

A **model** is a `.sql` file in `models/` containing **one `select` statement**. The file
name becomes the name of the table or view dbt creates. You never write `create table` or
`insert`. dbt generates that for you based on the model's **materialisation** (default:
`view`, which you set project-wide in lesson 0.3).

```sql
-- models/orders_per_day.sql
select
    order_date,
    count(*) as number_of_orders
from raw.orders
group by order_date
```

## Why it matters

Because a model is *just a select*, dbt can do everything else for you: decide whether to
build a view or a table, drop and recreate it safely, order it relative to other models,
run it in parallel, and later test and document it. You describe *what*, dbt handles *how*.

## How it works

```bash
dbt run
```

For each model, dbt:

1. **Compiles** it: renders any Jinja into plain SQL → `target/compiled/shopflow/models/orders_per_day.sql`
2. **Wraps** it in DDL for its materialisation → `target/run/shopflow/models/orders_per_day.sql`:

   ```sql
   create view "shopflow"."main"."orders_per_day__dbt_tmp" as (
       select order_date, count(*) as number_of_orders
       from raw.orders
       group by order_date
   );
   -- …then atomically swaps it into place as "orders_per_day"
   ```

3. **Executes** it in the warehouse and reports the result:

```text
1 of 1 START sql view model main.orders_per_day .......... [RUN]
1 of 1 OK created sql view model main.orders_per_day ..... [OK in 0.03s]
Done. PASS=1 WARN=0 ERROR=0 SKIP=0 NO-OP=0 TOTAL=1
```

`main.orders_per_day` = schema `main` (DuckDB's default) + model name. Query it like any
view:

```sql
select * from main.orders_per_day order by order_date limit 5;
```

### Building just one model

```bash
dbt run --select orders_per_day     # -s for short
```

You'll learn the full selection syntax in lesson 1.8.

## Common mistakes

- **Writing DDL in a model** (`create view ... as`). The model is only the `select`.
- **A trailing `;`.** dbt wraps your SQL in `create view ... as ( <your sql> )`, so a
  semicolon inside the parentheses is a syntax error on many adapters.
- **Looking for the model in the wrong schema.** It's built in the target's schema (`main`
  here), not in `raw`.
- **Editing `target/`.** It's regenerated every run.
- **Hard-coding `raw.orders`.** It works, but dbt doesn't know that this model depends on
  that table. Module 1 replaces it with `source()` and `ref()`, which is why this lesson
  leaves it in on purpose.

## Key takeaways

- A model = one `select` in `models/<name>.sql` → a view or table called `<name>`.
- `dbt run` compiles, wraps in DDL, and executes. Look in `target/` to see each step.
- Check your work in the warehouse: the relation exists, with the data you expect.

## Knowledge check

1. What determines the name of the view dbt builds from `models/orders_per_day.sql`?
   - [ ] A `name:` key inside the SQL
   - [x] The file name: orders_per_day
   - [ ] The first column
   > A model's name is its file name (without .sql).

2. Where can you see the exact `create view ...` statement dbt ran?
   - [ ] logs/dbt.log only
   - [ ] target/compiled/
   - [x] target/run/
   > target/compiled has your rendered select; target/run has it wrapped in the materialisation's DDL.

3. Why shouldn't a model end with a semicolon?
   - [ ] dbt strips it anyway
   - [x] dbt wraps the select in DDL, so a `;` inside it breaks the statement
   - [ ] Semicolons are only for tables
   > Your select is embedded in `create view ... as ( ... )`; a semicolon in the middle is a syntax error.
