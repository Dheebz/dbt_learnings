# Lesson 6.5: Limitations and adapter compatibility

## Learning objectives

- What Python models can't do, and the error each limitation gives.
- Which adapters run Python models, and where the code runs on each.
- How to debug a broken Python model one error at a time.

## The concept

Python models follow a few rules that SQL models don't, and dbt enforces each one with an error.
Most are checked when dbt **parses** the project, before anything runs:

| Rule | What breaks it | dbt says |
|---|---|---|
| No Jinja | `{{ ref('x') }}` in a `.py` file | `No jinja in python model code is allowed` |
| Literal arguments | `dbt.ref(name)` with a variable | `Error when trying to literal_eval an arg to dbt.ref(), dbt.source(), dbt.config() or dbt.config.get()` |
| One model function | no `def model(dbt, session)` | `dbt allows exactly one model defined per python file, found 0` |
| Return a DataFrame | a function without `return` | `model function should return only one dataframe object` |
| Table or incremental | `materialized="view"` | `Materialization "materialization_view_duckdb" only supports languages ['sql']` (when it **runs**) |

## Why it matters

These errors read strangely the first time you see them. Each one comes from the same fact: dbt
has to understand your project **without running your code**. It reads the Python source, finds
the `dbt.ref()` calls and evaluates their arguments, and builds the DAG from that. Once you know
that, the rules follow.

## How it works

### What else Python models can't do

- **No macros, no `var()`, no `{{ this }}`**: use `dbt.this`, and pass values through config
  (lesson 6.2).
- **No views or ephemeral models.** A Python model has to write a table, because its result only
  exists in the Python process. An ephemeral Python model is silently skipped by `dbt run`.
- **dbt unit tests** (data defined in YAML, checked against a model's output) support **SQL models
  only**. Data tests (`unique`, `not_null`, ...) work on any model.
- **Slower feedback**: dbt has to start Python, load the data into memory and write it back.

### Adapter compatibility

Whether Python models work, and **where the code runs**, depends on the adapter:

| Adapter | Python models? | Where the code runs | DataFrame you get |
|---|---|---|---|
| **dbt-duckdb** | ✅ | in the dbt process, on your machine | DuckDB relation (`.df()` → pandas) |
| **Snowflake** | ✅ | Snowpark, inside Snowflake | Snowpark DataFrame (`.to_pandas()`) |
| **Databricks** | ✅ | a Databricks cluster or serverless compute | PySpark DataFrame |
| **BigQuery** | ✅ | Dataproc (Spark), or BigQuery DataFrames | PySpark or BigFrames DataFrame |
| **Postgres, Redshift**, most others | ❌ | | |

Consequences:

- **Code isn't portable between adapters.** `dbt.ref("x").df()` is DuckDB. On Snowflake you'd write
  `dbt.ref("x").to_pandas()`, on Databricks you'd use PySpark. A SQL model moves between adapters
  far more easily.
- **Packages are installed differently.** On DuckDB they're in dbt's environment (`requirements.txt`).
  On Snowflake and Databricks, you list them in the model's config (`packages=[...]`) and the
  platform installs them.
- **Python model support varies by dbt engine too.** Check the docs for the engine and adapter
  you'll run in production before building on Python models.

### Debugging, in order

1. `dbt parse`: shows Jinja, literal-argument, model-function and return errors. Fix them first.
2. `dbt build --select +my_model`: shows materialisation errors and errors in your code. The
   traceback names a line in the compiled file under `target/compiled/`.
3. `print()` inside `model()` prints to the terminal while it runs. Use it, then remove it.

## Common mistakes

- **Looping over model names** with `dbt.ref(name)`: write one call per parent.
- **Printing instead of returning** the result.
- **Copying a Python model from Snowflake or Databricks docs**: the DataFrame API differs.
- **Choosing Python on an adapter that can't run it**: check before you design around it.

## Key takeaways

- dbt reads Python models without running them, so: no Jinja, literal arguments, one `model()`
  that returns a DataFrame.
- Python models are tables or incremental, never views or ephemeral.
- DuckDB, Snowflake, Databricks and BigQuery run them, each in its own place and with its own
  DataFrame API. Postgres and Redshift don't.
- Debug with `dbt parse` first, then `dbt build`.

## Knowledge check

1. Why can't you call dbt.ref() with a variable?
   - [ ] Variables aren't allowed in Python models
   - [x] dbt reads the calls from the source code to build the DAG, without running it
   - [ ] dbt.ref() only accepts constants for security
   > At parse time, dbt evaluates each call's arguments from the code. A variable has no value yet.

2. Which materialisations can a Python model use?
   - [ ] view and table
   - [x] table and incremental
   - [ ] any
   > A Python model's result only exists in the Python process, so dbt has to store it as a table.

3. Your team's warehouse is Postgres. What happens to a Python model?
   - [ ] It runs on your machine, as on DuckDB
   - [x] It can't run: dbt-postgres doesn't support Python models
   - [ ] It runs through PL/Python
   > Python models need adapter support. Postgres and Redshift don't have it.
