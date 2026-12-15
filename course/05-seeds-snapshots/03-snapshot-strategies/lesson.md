# Lesson 5.3: Snapshot strategies

## Learning objectives

- The **check** strategy, for sources without a trustworthy updated-at column.
- How to choose `check_cols`, and how to handle **hard deletes**.
- How to build models on top of a snapshot.

## The concept

dbt has two ways to decide whether a row has changed since the last snapshot:

| Strategy | A row has changed when… | Needs | Good for |
|---|---|---|---|
| `timestamp` | its `updated_at` is later than last time | a reliable updated-at column | most app tables (lesson 5.2) |
| `check` | any of its `check_cols` has a different value | nothing extra | tables with no timestamp, or one you can't trust |

`raw.products` has no updated-at column at all, so it needs `check`:

```yaml
- name: products_snapshot
  relation: source('shop', 'products')
  config:
    unique_key: id
    strategy: check
    check_cols: ["price_cents", "is_active"]
    hard_deletes: new_record
```

## Why it matters

Prices change. If `product_sales` multiplies today's price by last year's quantities, revenue
history is wrong. With a price history you can join each sale to the price **that was valid
when it happened**.

## How it works

### Choosing `check_cols`

`check_cols` decides which changes are worth a new version:

- **`check_cols: all`** compares every column. It's simple, but a fixed typo in a product name creates
  a new version that means nothing.
- **A list** of the columns you care about. A changed price or availability is history worth
  keeping; a renamed product isn't (here).

The check strategy compares values on every run, so on wide tables a short list is also cheaper.

### Hard deletes

What if a row disappears from the source? By default (`hard_deletes: ignore`), nothing happens:
the snapshot's last version stays "current" forever, which is a lie. Alternatives:

| `hard_deletes:` | When a row disappears… |
|---|---|
| `ignore` (default) | nothing: it stays current |
| `invalidate` | its current version is closed (`dbt_valid_to` is set) |
| `new_record` | its current version is closed **and** a final version with `dbt_is_deleted = True` is added |

`new_record` makes deletions explicit and queryable: "which products were removed, and when?"

### Building on a snapshot

A snapshot is a node like any other: `ref('products_snapshot')`, select it with
`dbt build --select products_snapshot+`. Put a light model on top that renames dbt's metadata
for humans:

```sql
select
    id as product_id,
    {{ cents_to_currency('price_cents') }} as price,
    dbt_valid_from as valid_from,
    dbt_valid_to as valid_to,
    dbt_valid_to is null as is_current,
    coalesce(cast(dbt_is_deleted as boolean), false) as is_deleted
from {{ ref('products_snapshot') }}
```

The price at the time of a sale is then a range join:

```sql
join product_price_history as p
  on p.product_id = items.product_id
 and orders.ordered_at >= p.valid_from
 and (orders.ordered_at < p.valid_to or p.valid_to is null)
```

### Other useful configs

- `dbt_valid_to_current: "to_date('9999-12-31')"`: use a far-future date instead of null for
  current rows, which makes range joins simpler.
- `snapshot_meta_column_names`: rename `dbt_valid_from` and the other metadata columns.
- `target_schema` / `schema`: snapshots often live in their own schema, so they're never dropped
  along with rebuildable models.

## Common mistakes

- **`check_cols: all`** on a table with noisy columns: versions that mean nothing.
- **Leaving `hard_deletes: ignore`** when rows really are deleted: phantom "current" rows.
- **Using check on a huge table** when a reliable timestamp exists: timestamp is cheaper.
- **Exposing raw snapshot columns** (`dbt_valid_to`) to analysts: wrap them in a model.

## Key takeaways

- `timestamp` trusts an updated-at column; `check` compares the values of `check_cols`.
- Choose `check_cols` deliberately: only changes that matter should create versions.
- `hard_deletes: new_record` records deletions as explicit versions.
- Build a readable model on top of each snapshot.

## Knowledge check

1. A source table has no updated-at column. Which strategy can you use?
   - [ ] timestamp
   - [x] check
   - [ ] Neither: such tables can't be snapshotted
   > check compares the checked columns' values on each run.

2. check_cols is [price_cents, is_active]. A product's name changes. What does the next snapshot record?
   - [x] Nothing
   - [ ] A new version
   - [ ] An error
   > Only changes to the checked columns create versions.

3. A product is deleted from the source, and hard_deletes is the default (ignore). What does the snapshot show?
   - [ ] A closed version
   - [x] Its last version, still marked current
   - [ ] Nothing: the rows are deleted too
   > With ignore, deletions go unnoticed. Use invalidate or new_record.
