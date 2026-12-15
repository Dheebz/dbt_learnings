# Lesson 6.3: DataFrames and dbt

## Learning objectives

- What `dbt.ref()` returns on DuckDB, and the ways to turn it into data.
- How types change between the warehouse and pandas, and back.
- How to return clean, typed columns from a Python model.

## The concept

A Python model moves data across a boundary twice:

```
warehouse table ──.df()──▶ pandas DataFrame ──your code──▶ DataFrame ──dbt──▶ warehouse table
```

Each crossing converts types. Most conversions are harmless. Some aren't, and they change the
table your model builds, and everything downstream of it.

## Why it matters

`customer_orders.lifetime_value` is `DECIMAL(12,2)`, chosen in lesson 2.6 so money never picks up
floating-point error. Read it with `.df()` and it's a `float64`. Return it, and the new table's
column is `DOUBLE`. Nothing fails, and a contract or a downstream join quietly changes.

## How it works

### What `dbt.ref()` returns

On dbt-duckdb, `dbt.ref("stg_orders")` is a **DuckDB relation**: a query that hasn't run yet.

| Call | You get | Needs |
|---|---|---|
| `.df()` | pandas DataFrame | pandas |
| `.pl()` | polars DataFrame | polars |
| `.arrow()` | Arrow table | pyarrow |
| (nothing) | the relation itself: `.filter()`, `.aggregate()`, `.project()` | nothing |

A model can return any of these. Returning a relation keeps the work in DuckDB:

```python
def model(dbt, session):
    return dbt.ref("stg_orders").aggregate("status, count(*) as number_of_orders")
```

That's still SQL, written as strings, so when the job fits SQL, a SQL model is clearer (lesson 6.4).

### Types across the boundary

What `.df()` gives you for ShopFlow's columns, with pandas 3:

| DuckDB | pandas | Back in DuckDB |
|---|---|---|
| `INTEGER` | `int32` | `INTEGER` |
| `VARCHAR` | `str` (StringDtype) | `VARCHAR` |
| `DATE` | `datetime64[us]` | **`TIMESTAMP`** |
| `DECIMAL(12,2)` | **`float64`** | **`DOUBLE`** |
| `INTEGER` with nulls, after a merge | `float64` (NaN) | **`DOUBLE`** |

Fix them before you return:

```python
df["first_order_date"] = df["first_order_date"].dt.date  # DATE again
df["number_of_orders"] = df["number_of_orders"].astype("int64")
```

Or put a typed SQL model on top that casts, or enforce a **contract** (lesson 2.6) so a type
change fails the build instead of slipping through.

### What pandas is good at

Row-to-row work within groups is where pandas shines. "Days since this customer's previous order":

```python
orders = orders.sort_values(["customer_id", "order_date", "order_id"])
orders["days_since_previous"] = orders.groupby("customer_id")["order_date"].diff().dt.days
```

Then **named aggregation** produces one row per group, with the column names you choose:

```python
cadence = orders.groupby("customer_id", as_index=False).agg(
    number_of_orders=("order_id", "count"),
    median_days_between_orders=("days_since_previous", "median"),
)
```

(SQL can do this too, with `lag()` and `median()`. Lesson 6.4 is about choosing.)

### Memory

`.df()` loads the **whole** relation into memory, in the dbt process. That's fine for ShopFlow's
400 orders. For 400 million, filter and aggregate in DuckDB first (`.filter()`, `.project()`,
`.aggregate()`), and call `.df()` on what's left.

## Common mistakes

- **Returning `datetime64` dates**, and getting `TIMESTAMP` columns.
- **Money as float**: `DECIMAL` becomes `float64` in pandas.
- **`.df()` on a huge table**, when a filter first would leave a few rows.
- **Forgetting `as_index=False`** (or `.reset_index()`): the group key becomes the index, and isn't
  written as a column.

## Key takeaways

- On DuckDB, `dbt.ref()` is a lazy relation. `.df()` makes it a pandas DataFrame.
- Types change at both crossings: dates become timestamps, decimals become floats.
- Fix types before returning, or enforce them with a contract.
- pandas is good at row-to-row work within groups. Aggregate in the warehouse first on big data.

## Knowledge check

1. A DATE column goes through .df() and is returned unchanged. What type is it in the new table?
   - [ ] DATE
   - [x] TIMESTAMP
   - [ ] VARCHAR
   > pandas stores dates as datetime64, which DuckDB writes back as TIMESTAMP. Use .dt.date.

2. What does dbt.ref("stg_orders") return on dbt-duckdb?
   - [ ] A pandas DataFrame
   - [x] A DuckDB relation, which hasn't run yet
   - [ ] The table's name as a string
   > Call .df() for pandas, or keep working with the relation in DuckDB.

3. A Python model needs 1,000 rows of a 500-million-row table. What should it do?
   - [ ] Call .df() and filter in pandas
   - [x] Filter the relation in DuckDB, then call .df()
   > .df() loads everything into memory. Let the database do the filtering.
