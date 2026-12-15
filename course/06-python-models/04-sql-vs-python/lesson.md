# Lesson 6.4: When to use SQL vs Python

## Learning objectives

- What each language is good at in a dbt project.
- What a Python model costs, even when it works.
- How to refactor a Python model that should be SQL.

## The concept

dbt's own guidance is short: **use SQL unless you have a reason not to.** Python models exist
for the jobs SQL can't do, or does badly. They aren't an alternative syntax for joins and
group-bys.

| Job | SQL | Python |
|---|---|---|
| Filter, join, aggregate, window, pivot | ✅ the natural fit | works, but longer |
| Typed money and dates | ✅ types are explicit | ⚠️ conversions on the way in and out (lesson 6.3) |
| Statistics beyond `avg`/`median`/`stddev` (regressions, clustering, forecasting) | ❌ | ✅ scikit-learn, statsmodels |
| Complex string parsing, fuzzy matching | ⚠️ regex only | ✅ |
| Calling a library or an algorithm (geocoding with a local dataset, NLP) | ❌ | ✅ |
| Readable by every analyst on the team | ✅ | ⚠️ depends on the team |

## Why it matters

A Python model that could have been SQL still works, but it has costs:

- **It's slower.** The data leaves the database, goes through pandas, and is written back. On
  Snowflake or Databricks, it also starts a separate Python environment.
- **Types drift.** `DECIMAL` becomes `float64`, dates become timestamps (lesson 6.3).
- **It's harder to review.** Most of a dbt team reads SQL every day. Fewer read pandas well.
- **It loses SQL features**: no views, no ephemeral, no Jinja, no macros, no `var()`.
- **It needs packages** pinned and installed wherever dbt runs.

## How it works

### Questions to ask before writing Python

1. Can I write this as `select … from … where … group by …`, perhaps with a window function? Use SQL.
2. Is there a SQL function for it? DuckDB has `median`, `quantile_cont`, `regr_slope`,
   `levenshtein`, `regexp_extract`, list and struct functions... Use SQL.
3. Do I need a library, an algorithm or a loop SQL can't express? **Now** use Python.
4. If you do use Python, keep the model **small**: prepare the data in SQL models, do only the
   Python-specific step in Python, and clean up or cast in a SQL model after it.

### Refactoring Python to SQL

The same as any refactor (lesson 1.4): keep the output identical, prove it, then delete the old one.

```bash
dbt show --select payment_method_share --limit 10     # 1. record what the Python version returns
# 2. write payment_method_share.sql, and delete payment_method_share.py
dbt build --select payment_method_share               # 3. build and test the SQL version
dbt show --select payment_method_share --limit 10     # 4. compare
```

The SQL and Python files can't exist side by side: dbt refuses to parse two models with the same name.

### Each pandas step has a SQL equivalent

| pandas | SQL |
|---|---|
| `df[df["status"] == "success"]` | `where status = 'success'` |
| `df.groupby("x", as_index=False).agg(n=("id", "count"))` | `select x, count(*) as n … group by x` |
| `df["v"] / df["v"].sum()` | `v / sum(v) over ()` |
| `df.sort_values("v")` | (no need: tables have no order. Sort when you query.) |
| `groupby("c")["d"].diff()` | `d - lag(d) over (partition by c order by d)` |

## Common mistakes

- **Choosing Python because you know pandas better.** The model outlives the decision, and so
  does the next person who reads it.
- **Doing everything in one big Python model**: prepare and clean in SQL, keep Python for the one
  step that needs it.
- **Sorting inside a model**: a table has no order, so `sort_values` (or `order by`) in a model is
  wasted work.

## Key takeaways

- SQL by default. Python when you need a library, an algorithm or a computation SQL can't express.
- Python models cost speed, type fidelity, reviewability and SQL features.
- Keep Python models small, with SQL models on either side.
- Refactor Python to SQL like any refactor: same output, proven, then delete the old file.

## Knowledge check

1. A model filters payments and totals them per method. Which language?
   - [x] SQL
   - [ ] Python
   > Filter and group by are exactly what SQL is for, and the total stays DECIMAL.

2. A model needs to forecast next month's orders with a statistics library. Which language?
   - [ ] SQL
   - [x] Python
   > A library or an algorithm SQL can't express is the reason Python models exist.

3. Which of these is a cost of a Python model on any adapter?
   - [ ] It can't have tests
   - [ ] It doesn't appear in the DAG
   - [x] It can't use Jinja, macros or var()
   > It has tests, docs and lineage like any model, but no Jinja.
