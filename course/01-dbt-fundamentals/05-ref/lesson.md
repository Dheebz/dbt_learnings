# Lesson 1.5: Understanding ref()

## Learning objectives

- What `ref()` does at compile time, and why it beats a hard-coded table name.
- How `ref()` builds the **DAG** (dependency graph) that decides build order.
- How to inspect dependencies with `dbt ls` and the manifest.

## The concept

`{{ ref('stg_orders') }}` does two jobs at once:

1. **Resolves a name to a relation.** At compile time it becomes the fully qualified table
   or view for the *current target*: `"shopflow"."main"."stg_orders"` in dev, maybe
   `"analytics"."prod"."stg_orders"` in prod.
2. **Declares a dependency.** dbt records *"this model depends on stg_orders"*, and from
   every `ref()` in the project it builds a **directed acyclic graph (DAG)**:

```text
source.shop.customers ─> stg_customers ─┐
source.shop.orders    ─> stg_orders    ─┼─> customer_orders
source.shop.payments  ─> stg_payments  ─┘        ^ built last, after all three parents
```

## Why it matters

| Hard-coded `main.stg_orders` | `{{ ref('stg_orders') }}` |
|---|---|
| dbt might build this model *before* stg_orders → stale or missing data | dbt builds parents first, always |
| breaks when you switch target/schema | resolves per environment |
| invisible in lineage | appears in the DAG, docs and `dbt ls` |
| `--select +model` can't find parents | graph selection just works |

The DAG is also why dbt can run models **in parallel** (`threads: 4`): models with no path
between them build at the same time.

## How it works

```sql
-- models/marts/customer_orders.sql
with customers as (
    select * from {{ ref('stg_customers') }}
),
orders as (
    select * from {{ ref('stg_orders') }}
),
…
```

Compile it to see the substitution:

```bash
dbt compile --select customer_orders
```

```sql
with customers as (
    select * from "shopflow"."main"."stg_customers"
), …
```

Ask dbt about the graph:

```bash
dbt ls --select +customer_orders      # the model and everything upstream of it
dbt ls --select stg_orders+           # stg_orders and everything downstream
```

Behind the scenes it's all in `target/manifest.json`. Each node has `depends_on.nodes`:

```json
"model.shopflow.customer_orders": {
  "depends_on": { "nodes": ["model.shopflow.stg_customers",
                            "model.shopflow.stg_orders",
                            "model.shopflow.stg_payments"] }
}
```

### Why "acyclic"?

If A refs B and B refs A, there's no valid build order. dbt refuses with a *"Found a
cycle"* error. Cycles usually mean two models should be restructured into a shared parent.

## Common mistakes

- **`ref('stg_orders.sql')`** or a path. `ref()` takes the model **name** only.
- **Hard-coding a model's relation** (`from main.stg_orders`) "because it's the same".
  It silently drops the dependency.
- **Quoting the Jinja inside a string**: `'{{ ref("x") }}'`. That's a string literal, not a table.
- **Left vs inner join for "all customers".** A customer with no orders disappears with an
  inner join. Use `left join` and `coalesce` the counts to 0.

## Key takeaways

- `ref()` = relation name for this target **+** a dependency edge in the DAG.
- dbt builds in DAG order, in parallel where it can.
- `dbt ls --select +model` / `model+` and the manifest show you the graph.

## Knowledge check

1. What does `ref()` add that a hard-coded `main.stg_orders` doesn't?
   - [ ] Faster queries
   - [x] A dependency in the DAG, so dbt builds stg_orders first and resolves the right schema per target
   - [ ] Automatic tests
   > ref() both resolves the relation for the current target and records the dependency.

2. What does `dbt ls --select +customer_orders` list?
   - [ ] Models downstream of customer_orders
   - [x] customer_orders and everything upstream of it
   - [ ] Only customer_orders
   > A `+` before the name means "and its ancestors"; after the name means "and its descendants".

3. Model A refs B, and B refs A. What happens?
   - [ ] dbt builds them alphabetically
   - [x] dbt fails with a cycle error: there's no valid build order
   - [ ] dbt builds both twice
   > The graph must be acyclic.
