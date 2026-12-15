# Lesson 0.1: What is dbt?

## Learning objectives

By the end of this lesson you will understand:

- What dbt does, and what it deliberately does **not** do.
- Where dbt fits into a data engineering workflow.
- Why SQL transformations benefit from software-engineering practices.

## The concept

**dbt** (data build tool) turns `SELECT` statements into tables and views in your warehouse.
You write a `.sql` file containing one `select`. dbt wraps it in the right DDL, runs it in
dependency order, tests it and documents it.

That's it. dbt doesn't move data between systems, schedule jobs or host a database. It is
the **T** in **ELT**: it transforms data that is *already in* your warehouse, using the
warehouse's own SQL engine.

```text
 sources ──E──L──> warehouse.raw ──T: dbt──> warehouse.analytics ──> BI / ML
 app DB, APIs      untouched copies          clean, tested, documented
```

## Why it matters

Before dbt, transformations usually lived in one of two places:

1. **A folder of SQL scripts** run by cron, in an order someone wrote down once. No tests,
   no docs, and nobody knows which dashboard breaks if you rename a column.
2. **Stored procedures or GUI ETL tools.** Logic is hidden, hard to review, and impossible to
   diff in Git.

dbt brings the practices that make application code reliable to analytics SQL:

| Software practice | What dbt gives you |
|---|---|
| Modules and imports | One model per file; `ref()` builds the dependency graph |
| Version control | Everything is plain text: SQL, YAML, Jinja, all in Git |
| Tests | `unique`, `not_null`, relationships, custom SQL tests |
| Environments | dev and prod targets from the same code |
| Docs | Generated docs and lineage graphs from your project |

## How it works

Here is the kind of ad-hoc query every analyst has written. It's revenue per order status,
straight from the raw tables:

```sql
select
    lower(o.status)                  as status,
    count(distinct o.id)             as orders,
    sum(p.amount_cents) / 100.0      as revenue
from raw.orders as o
join raw.payments as p on p.order_id = o.id
where p.status = 'success'
group by 1
order by revenue desc
```

It works. But look at what's baked in:

- **Cleaning logic** (`lower(status)`, cents → dollars) that every other query has to repeat.
- **Hard-coded table names** (`raw.orders`). If the loader renames the schema, every query breaks.
- **No guarantee** that `orders.id` is unique. If it isn't, revenue is silently wrong.

In dbt, the cleaning happens once in a *staging model*. Everything downstream builds on it
with `ref()`, and tests guard the assumptions. You'll do exactly that refactor in Module 1.
First, you need to feel the "before" picture.

## Meet ShopFlow

Throughout this course you'll build the analytics project for **ShopFlow**, a fictional online
shop selling outdoor gear. An ingestion tool has landed five tables in the `raw` schema of a
local **DuckDB** warehouse:

| Table | What's in it | The mess you'll clean up |
|---|---|---|
| `raw.customers` | who signed up | emails in random case, stray spaces |
| `raw.orders` | one row per order | `status` in `Mixed`, `UPPER`, `lower` case |
| `raw.order_items` | products in each order | prices in **cents** |
| `raw.products` | the catalogue | prices in cents |
| `raw.payments` | payment attempts | failed attempts and retries, amounts in cents |

> **DuckDB** is an analytical database that runs *inside* your process and stores everything in
> one file, like SQLite but built for analytics. No server, no account, no cost. That's ideal
> for learning: your whole warehouse is `workspace/warehouse/shopflow.duckdb`.

## Common mistakes

- **Thinking dbt loads data.** It doesn't. If data isn't in the warehouse, dbt can't see it.
  Loading is someone else's job: Fivetran, Airbyte, dlt, a Python script.
- **Thinking dbt is a database.** It's a compiler and runner. The *warehouse* does the work.
- **Treating dbt as "just SQL files".** The value is the graph, the tests and the
  conventions. Bring the discipline as well as the files.

## Key takeaways

- dbt = the **T** in ELT: version-controlled `select` statements → tables and views.
- It runs your SQL **inside** the warehouse, in dependency order.
- It brings modularity, testing, docs and Git workflows to analytics code.
- ShopFlow's raw data lives in DuckDB's `raw` schema, untouched and messy.

## Knowledge check

1. Which part of ELT does dbt perform?
   - [ ] Extract: pulling data out of source systems
   - [ ] Load: copying data into the warehouse
   - [x] Transform: reshaping data already in the warehouse
   > dbt only transforms data that has already been loaded. Extraction and loading are done by other tools.

2. Where does the SQL in a dbt model actually execute?
   - [ ] On the dbt server
   - [x] In the data warehouse (here, DuckDB)
   - [ ] In Python, row by row
   > dbt compiles your model to SQL and sends it to the warehouse, which does all the heavy lifting.

3. Why is `lower(status)` repeated across many ad-hoc queries a problem?
   - [ ] It is slow in DuckDB
   - [x] The same cleaning rule lives in many places, so it drifts and is hard to change
   - [ ] SQL doesn't allow functions in `group by`
   > Duplicated logic is the core pain dbt's staging layer solves: clean once, `ref()` everywhere.
