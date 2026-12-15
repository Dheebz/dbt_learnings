# Lesson 5.2: What are snapshots?

## Learning objectives

- Why history **disappears** from mutable source tables, and how snapshots keep it.
- How to define a snapshot in YAML, and the columns dbt adds.
- The **timestamp** strategy: exactly what it can and can't see.

## The concept

Source tables are usually **mutable**: when an order ships, the app runs
`update orders set status = 'shipped'`, and the fact that it was `placed` yesterday is gone.
Your models only ever see the latest state.

A **snapshot** fixes that. Each time you run `dbt snapshot`, dbt compares the source with what it
recorded last time and, for every row that changed, **closes** the old version and **inserts** a new
one. The result is a *type-2 slowly changing dimension*:

| id | status | dbt_valid_from | dbt_valid_to |
|---|---|---|---|
| 2 | SHIPPED | 2025-08-20 17:39 | 2026-01-05 10:00 |
| 2 | Completed | 2026-01-05 10:00 | *null* (current) |

## Why it matters

- **"What was true then?"** Order status on the last day of the quarter, a product's price on the day
  it was sold, a customer's country before they moved.
- **Auditing.** When a number changes, you can see which rows changed and when.
- **History you can't get back.** If you don't snapshot it, it's gone. Snapshots are the one
  part of a dbt project that **can't be rebuilt** from the source, so start them early.

## How it works

### Defining a snapshot (dbt 1.9+)

Snapshots are defined in YAML, in `snapshots/`:

```yaml
# snapshots/_snapshots.yml
snapshots:
  - name: orders_snapshot
    relation: source('shop', 'orders')   # what to snapshot
    config:
      unique_key: id                     # identifies "the same row" across runs
      strategy: timestamp
      updated_at: _etl_loaded_at         # when the row last changed
```

(Older projects define snapshots as `{% snapshot %}` blocks in `.sql` files. Both still work, and
the YAML form is the current recommendation.)

```bash
dbt snapshot          # take a snapshot (dbt build does it too, in DAG order)
```

### The columns dbt adds

| column | meaning |
|---|---|
| `dbt_valid_from` | when this version became true |
| `dbt_valid_to` | when it stopped being true; **null = current** |
| `dbt_updated_at` | the `updated_at` value that produced this version |
| `dbt_scd_id` | a unique id for this version, which makes a good test target |

Current rows: `where dbt_valid_to is null`. State as of a date:
`where dbt_valid_from <= '2026-01-01' and (dbt_valid_to > '2026-01-01' or dbt_valid_to is null)`.

### The timestamp strategy

On each run, a row gets a new version if its `updated_at` is **later** than the one recorded.
It's efficient and precise, as long as the timestamp is trustworthy:

- a change with a new `updated_at` → **new version**;
- a change *without* a new `updated_at` → **invisible**: the timestamp strategy trusts the
  timestamp completely. (Lesson 5.3's `check` strategy is the alternative.)

### Snapshot raw data

Snapshot the **source** (or a very light select over it), not a staging model or a mart. Business
logic changes; history should record what the source *said*, so you can reinterpret it later.

### Snapshots run on a schedule

A snapshot only sees the state at the moment it runs. Changes that happen and revert between two
runs are never recorded. In production, snapshots run on a schedule (hourly or daily), usually
just after the EL load.

## Common mistakes

- **Starting snapshots too late.** History before the first run is lost.
- **A `unique_key` that isn't unique**: versions get tangled. Test the source's key.
- **Snapshotting a model with logic**: change the logic and the history means something different.
- **An `updated_at` that doesn't move** when rows change: those changes are invisible.
- **Dropping a snapshot table** "to rebuild it": you can't. The history is gone for good.

## Key takeaways

- Snapshots keep the history that mutable sources overwrite (SCD type 2).
- Define them in YAML: `relation`, `unique_key`, `strategy`, `updated_at`.
- `dbt_valid_to is null` marks the current version.
- The timestamp strategy sees exactly the changes that move `updated_at`.

## Knowledge check

1. How do you select the current version of each order from a snapshot?
   - [ ] `where dbt_valid_from is null`
   - [x] `where dbt_valid_to is null`
   - [ ] `order by dbt_updated_at desc limit 1`
   > The current version is the one that hasn't been closed yet.

2. Using the timestamp strategy, a row's status changes but its updated_at doesn't. What does the next snapshot record?
   - [ ] A new version
   - [x] Nothing: the change is invisible to the timestamp strategy
   - [ ] An error
   > The timestamp strategy trusts updated_at completely.

3. Why snapshot the source rather than a mart?
   - [x] Marts contain logic that can change, which would change what the history means
   - [ ] dbt can't snapshot models
   - [ ] Sources are faster
   > Record what the source said, and reinterpret it later with today's logic.
