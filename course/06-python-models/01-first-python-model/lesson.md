# Lesson 6.1: Your first Python model

## Learning objectives

- How dbt Python models differ from SQL models, and where the Python runs.
- The `model(dbt, session)` function, `dbt.ref()`, and returning a DataFrame.
- How to add pandas to the project's pinned requirements.

## The concept

Since dbt 1.3, a model can be a `.py` file instead of a `.sql` file:

```python
# models/marts/orders_by_weekday.py
def model(dbt, session):
    orders = dbt.ref("stg_orders").df()
    orders["weekday"] = orders["order_date"].dt.day_name()
    return orders.groupby("weekday", as_index=False).agg(number_of_orders=("order_id", "count"))
```

It's still a model. It has a name (the file name), parents (`dbt.ref`), children (anything that
`ref('orders_by_weekday')`s it), tests, docs and a place in the DAG. The difference is what dbt does with it:

| | SQL model | Python model |
|---|---|---|
| You write | a `select` (with Jinja) | a function `model(dbt, session)` that returns a DataFrame |
| dbt compiles it to | SQL, and wraps it in `create table/view as` | a Python script, with your function and dbt's helpers |
| It runs | in the warehouse | wherever the adapter runs Python (see below) |
| Materialisations | view, table, incremental, ephemeral | table, incremental |
| Jinja | yes | **no** |

## Why it matters

SQL is the right tool for most transformations. A few jobs are easier in Python: statistics,
string parsing, calling a library, machine-learning features. Python models let those live **in**
the dbt project, with lineage, tests and docs, instead of in a separate script nobody can find.

## How it works

### The function

Every Python model defines exactly one function, called `model`, with two arguments:

- **`dbt`** is your handle on the project: `dbt.ref("x")`, `dbt.source("shop", "orders")`,
  `dbt.config(...)`, `dbt.this`, `dbt.is_incremental`.
- **`session`** is the adapter's connection. On DuckDB, it's a DuckDB connection, so
  `session.sql("select 42")` works.

It must **return one DataFrame**. dbt writes that DataFrame to the warehouse as the model's table.

### `dbt.ref()` on DuckDB

On dbt-duckdb, `dbt.ref("stg_orders")` returns a **DuckDB relation**: a lazy query, not data. Call
`.df()` to fetch it as a **pandas** DataFrame (`.pl()` for polars, `.arrow()` for Arrow). You can
also return the relation itself, and dbt-duckdb writes it without pandas at all.

### Where the Python runs

This depends on the adapter. On Snowflake, the code runs in Snowpark, inside the warehouse. On
Databricks it runs on a Spark cluster, and on BigQuery in Dataproc or BigQuery DataFrames. On
**dbt-duckdb** it runs **in the dbt process itself**, on your machine, in your `.venv`.

So the packages your models import must be installed where dbt runs. That's ShopFlow's
`requirements.txt`, pinned exactly like dbt:

```
pandas==3.1.2
```

```bash
mise run deps        # uv pip install -r requirements.txt
```

### Building and inspecting it

Python models are selected, built and tested like any other model:

```bash
dbt build --select +orders_by_weekday
dbt show --select orders_by_weekday
```

```
1 of 1 OK created python table model main.orders_by_weekday .......... [OK in 0.31s]
```

The compiled script is in `target/compiled/shopflow/models/marts/orders_by_weekday.py`: your
function, then the code dbt added to make `dbt.ref` work. `print()` output appears in the terminal
while the model runs, which helps with debugging.

## Common mistakes

- **Forgetting to install pandas**: `ModuleNotFoundError: No module named 'pandas'` from dbt.
- **Returning nothing**: dbt refuses to parse a model function without a `return`.
- **Naming the function something else**: dbt needs exactly one `def model(dbt, session)`.
- **Using `{{ ref() }}`**: Python models can't contain Jinja. Use `dbt.ref()`.

## Key takeaways

- A Python model is a `.py` file whose `model(dbt, session)` function returns a DataFrame.
- `dbt.ref()` and `dbt.source()` give it parents, so it sits in the DAG like any model.
- On DuckDB, the Python runs in dbt's own environment. Pin its packages in requirements.txt.
- Python models are tables (or incremental). No views, no ephemeral, no Jinja.

## Knowledge check

1. What must a Python model's model() function return?
   - [ ] A SQL string
   - [x] One DataFrame
   - [ ] Nothing: it writes the table itself
   > dbt writes the returned DataFrame to the warehouse as the model's table.

2. Where does a Python model run on dbt-duckdb?
   - [ ] In a Spark cluster
   - [ ] Inside the DuckDB server
   - [x] In the dbt process, in your own Python environment
   > dbt-duckdb runs Python models locally, so their packages must be installed where dbt is.

3. How does a Python model read stg_orders?
   - [ ] {{ ref('stg_orders') }}
   - [x] dbt.ref("stg_orders")
   - [ ] pandas.read_sql("stg_orders")
   > dbt.ref() both reads the data and records the dependency in the DAG.
