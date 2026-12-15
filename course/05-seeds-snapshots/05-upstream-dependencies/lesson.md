# Lesson 5.5: Building what changed upstream

## Learning objectives

- Select a source and everything downstream of it.
- Save named selections in `selectors.yml`.
- Use `source_status:fresher+` and `--state` to build only what has new data.

## The concept

Until now, `dbt build` rebuilt everything. On ShopFlow's 20 models that takes seconds. On a
project with 800 models and sources that load at different times, it's slow and expensive, and
mostly redundant: if only `raw.payments` got new rows, why rebuild the product catalogue?

dbt's graph already knows what depends on what. You just have to select from it:

```bash
dbt build --select source:shop.payments+       # everything built from raw.payments
dbt build --select tag:pii+                     # everything built from personal data
dbt build --select source_status:fresher+ --state last_run   # everything with new data
```

## Why it matters

Selection is how real pipelines stay fast and cheap: build the slice that changed, test it,
publish it. It's also how you answer questions about the graph: "which models touch personal
data?" is `dbt ls --select tag:pii+`.

## How it works

### Sources in selectors

| Selector | Selects |
|---|---|
| `source:shop` | every table of the shop source |
| `source:shop.orders+` | `raw.orders` and everything downstream |
| `tag:pii+` | everything tagged pii (the customers source, lesson 2.3) and downstream |

`+` after a selector means "and its children". Before it (`+customer_orders`) means "and its parents".

### `source_status:fresher`

`dbt source freshness` writes `target/sources.json`: each source table's newest
`max_loaded_at`. Keep a copy of it from the last run, and dbt can compare:

```bash
dbt source freshness                    # 1. after the last build
cp target/sources.json last_run/        #    keep the results
# ... the EL tool loads new payments ...
dbt source freshness                    # 2. check again
dbt build --select source_status:fresher+ --state last_run
```

`source_status:fresher` selects the source tables whose `max_loaded_at` is later now than in
`last_run/sources.json`. With `+`, it selects everything built from them. In production, the
scheduler keeps the last run's artifacts, so this becomes one line in a job.

> Staging models here are **views**, so they're never stale. Rebuilding them is cheap, but the point
> is the **tables** downstream: `customer_orders`, `revenue_by_status` and the rest.

### Named selectors: `selectors.yml`

Long selections belong in the project, not in someone's shell history. `selectors.yml` sits next to
`dbt_project.yml`:

```yaml
selectors:
  - name: fresh_sources
    description: Everything downstream of a source with newer data than at the last run.
    definition:
      method: source_status
      value: fresher
      children: true
```

```bash
dbt build --selector fresh_sources --state last_run
dbt ls --selector fresh_sources --state last_run      # preview what it would build
```

A definition can combine selections with `union:` and `intersection:`, and drop some with
`exclude:`. One selector can be marked `default: true`, so a bare `dbt build` uses it.

## Common mistakes

- **Forgetting `+`**: `source_status:fresher` alone selects the sources, and builds nothing.
- **Comparing with the wrong state**: `--state` must hold the `sources.json` of the last run. Without
  it, dbt has nothing to compare with.
- **Not running `dbt source freshness` first**: there's no current `sources.json` to compare.
- **Assuming selection includes parents**: `fresh_sources` doesn't rebuild `stg_orders` when only
  payments changed. That's right here, because a table built from both reads `stg_orders` as it is.

## Key takeaways

- `source:shop.payments+` selects a source table and everything downstream.
- `source_status:fresher+ --state <dir>` selects what has new data since the saved run.
- `selectors.yml` gives selections names, descriptions and one place to change them.
- `dbt ls` previews a selection without building anything.

## Knowledge check

1. What does `dbt build --select source:shop.orders+` build?
   - [ ] Only stg_orders
   - [x] Everything built, directly or indirectly, from raw.orders
   - [ ] raw.orders itself
   > A source is the starting point. + adds every node downstream of it.

2. What does source_status:fresher compare?
   - [ ] Each source's row count with the last run
   - [x] Each source's max_loaded_at with the --state folder's sources.json
   - [ ] The manifest with the --state folder's manifest
   > It needs freshness results from now and from the last run. Comparing manifests is state:modified.

3. How do you preview what a selector would build?
   - [ ] dbt build --dry-run
   - [x] dbt ls --selector <name>
   - [ ] dbt compile --selector <name>
   > dbt ls lists the selected nodes without running anything.
