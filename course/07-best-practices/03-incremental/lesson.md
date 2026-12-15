# Lesson 7.3: Incremental models

## Learning objectives

- What an incremental model does on its first run, on later runs, and with `--full-refresh`.
- How `is_incremental()`, `{{ this }}` and `unique_key` work together.
- Lookback windows for late-arriving data, and the trade-offs incremental models bring.

## The concept

A **table** model is rebuilt from scratch on every run. For ShopFlow's 750 payments, that takes
milliseconds. For a payments table that grows by a million rows a day, rebuilding years of history
every hour is slow and expensive, and almost all of that work repeats the last run.

An **incremental** model builds the table once, then on each later run processes **only the new
rows**, and adds them to the table it already has:

```sql
{{ config(materialized='incremental', unique_key='payment_id') }}

select * from {{ ref('stg_payments') }}
where status = 'success'
{% if is_incremental() %}
  and created_at > (select max(created_at) from {{ this }})
{% endif %}
```

| Run | `is_incremental()` | What dbt does |
|---|---|---|
| First (table doesn't exist) | false | `create table … as` the whole query |
| Later | true | runs the filtered query, then adds the result to the table |
| `--full-refresh` | false | drops the table and rebuilds it all |

## Why it matters

Incremental models are how dbt projects scale to large event data: payments, page views, sensor
readings. They're also the easiest models to get subtly wrong. A missed late row, a duplicate, a
deletion that never arrives. So use them when a table is too big to rebuild, not before.

## How it works

### `is_incremental()` and `{{ this }}`

- `is_incremental()` is true when the model is incremental, its table already exists, and you
  didn't pass `--full-refresh`.
- `{{ this }}` is the model's **own** table, the one already in the warehouse. Compare with it to
  find where the last run stopped: `select max(created_at) from {{ this }}`.

### `unique_key`: inserting or replacing

Without `unique_key`, new rows are **appended**, and a row processed twice appears twice. With
`unique_key='payment_id'`, rows whose key is already in the table are **replaced**. On dbt-duckdb
the default strategy is `delete+insert`: delete the matching keys, then insert the new rows. dbt
also supports `append` and `merge`, depending on the adapter.

### Late-arriving data: a lookback window

`created_at > max(created_at)` misses any payment that arrives **late**, with a timestamp before the
newest one already loaded. The fix is to look back a little further, and let `unique_key` remove the
overlap:

```sql
and created_at >= (select max(created_at) - interval 3 day from {{ this }})
```

Each run reprocesses the last three days. That's a bit more work, but late rows (and corrections to
recent rows) are picked up, and nothing is duplicated.

### What incremental runs miss

- **Changes older than the window**: a corrected payment from last year isn't reprocessed.
- **Deletions**: a row deleted from the source is still in the table.
- **Logic changes**: if you change how a column is calculated, existing rows keep the old value.

`dbt run --full-refresh --select successful_payments` fixes all three by rebuilding everything.
Teams often schedule one weekly, and always run one after changing the model's logic.

### Schema changes

`on_schema_change` decides what happens when you add a column: `ignore` (the default: the new
column isn't added), `append_new_columns`, `sync_all_columns`, or `fail`.

## Common mistakes

- **No `unique_key` with a lookback window**: every rerun duplicates the overlap.
- **Filtering with `>` and no lookback**: late rows are silently lost.
- **Forgetting `--full-refresh` after changing the logic**: old rows keep the old logic.
- **Making everything incremental.** For small tables, `table` is simpler and always correct.

## Key takeaways

- An incremental model builds once, then processes only new rows on each run.
- `is_incremental()` switches on the filter, and `{{ this }}` is the table so far.
- `unique_key` replaces reprocessed rows instead of duplicating them.
- A lookback window catches late data. `--full-refresh` catches everything else.

## Knowledge check

1. When is is_incremental() false?
   - [ ] On every run of an incremental model
   - [x] On the first run, and with --full-refresh
   - [ ] When the model has no unique_key
   > It's true only when the table already exists and you aren't rebuilding it.

2. A lookback window reprocesses the last 3 days on every run. What stops those rows being duplicated?
   - [ ] is_incremental()
   - [x] unique_key
   - [ ] on_schema_change
   > Rows whose key is already in the table are replaced, not added again.

3. A payment is deleted from the source. What happens to it in the incremental table?
   - [x] It stays until a --full-refresh
   - [ ] It's deleted on the next run
   - [ ] The next run fails
   > An incremental run only looks at recent source rows, so it never sees the deletion.
