# Lesson 1.1: Understanding models

## Learning objectives

- What makes a good model: one business concept, one file, one `select`.
- How to structure a model with **CTEs**: import → logic → final.
- How to turn an ad-hoc query into a model, and inspect it with `dbt compile` and `dbt show`.

## The concept

You built a model in lesson 0.8. Now let's look at what a *good* one looks like. A model
should:

- **Represent one thing**: "revenue by order status", "a customer", "an order".
- **Be readable top to bottom**, like a well-structured function.
- **Be named for what it contains**: `revenue_by_status`, not `query_final_v2`.

The dbt community's house style organises a model as a chain of **CTEs** (`with` clauses):

```sql
with

-- 1. import CTEs: one per input, select * and nothing else
orders as (
    select * from raw.orders
),

payments as (
    select * from raw.payments
),

-- 2. logical CTEs: one transformation step each, named for what they do
successful_payments as (
    select order_id, amount_cents
    from payments
    where status = 'success'
),

-- 3. final CTE: the shape this model promises to the world
final as (
    select ...
    from orders
    join successful_payments on ...
)

select * from final
```

## Why it matters

- **Inputs are visible at the top.** You can see a model's dependencies without reading
  the logic, and in lesson 1.4 you'll swap them for `ref()` and `source()` in one place.
- **Each step is debuggable.** Change the last line to `select * from successful_payments`
  and `dbt show` that step.
- **Reviews get easier.** A diff touches one named step, not a 60-line nested subquery.

## How it works

Two commands let you look at a model *without* building it:

```bash
dbt compile --select revenue_by_status   # render Jinja → target/compiled/…
dbt show --select revenue_by_status      # compile AND run the select, preview 5 rows
```

`dbt show` is your fast feedback loop: no table is created, you just see results. Use
`--limit 20` for more rows.

When you're happy, build it:

```bash
dbt run --select revenue_by_status
```

## Common mistakes

- **Doing everything in one giant `select`** with nested subqueries. Split it into CTEs.
- **Import CTEs that filter or rename.** Keep them `select *`. Logic goes in logical CTEs.
- **Mixing grains.** One model, one level of detail: per order, per customer, per status.
- **An `order by` you rely on downstream.** Table order isn't guaranteed. It's fine for a
  report-style model, but never depend on it in a join.

## Key takeaways

- One model = one concept = one file = one `select`.
- Structure: import CTEs → logical CTEs → `final` → `select * from final`.
- `dbt show` previews a model's results without building it.

## Knowledge check

1. What belongs in an *import* CTE?
   - [ ] Filters and renames
   - [x] `select *` from one input, nothing else
   - [ ] The final join
   > Import CTEs just declare inputs; transformation happens in logical CTEs.

2. What does `dbt show --select my_model` do?
   - [ ] Builds the model as a table
   - [x] Compiles and runs the select, previewing results without creating anything
   - [ ] Shows the model's documentation
   > It's a quick preview: no relation is created in the warehouse.

3. Why end with `select * from final`?
   - [x] It makes the model's output shape explicit and easy to debug by swapping the CTE name
   - [ ] dbt requires a CTE called final
   - [ ] It's faster
   > It's a convention. The final CTE is the model's contract, and you can preview any step by changing one word.
