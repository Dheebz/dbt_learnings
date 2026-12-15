# Lesson 3.4: relationships

## Learning objectives

- What **referential integrity** is, and why your warehouse doesn't enforce it for you.
- The `relationships` test: it goes on the child column and points to the parent.
- What a relationships failure means, and what it doesn't.

## The concept

A **foreign key** is a column whose values must exist somewhere else: every
`stg_orders.customer_id` should be a real `stg_customers.customer_id`. In an application database,
a foreign-key constraint enforces that. In an analytics warehouse, almost nothing does: the EL tool
copies tables independently, at different times, and upstream deletes don't cascade.

The `relationships` test checks it for you:

```yaml
- name: stg_orders
  columns:
    - name: customer_id                  # the CHILD column…
      data_tests:
        - relationships:
            arguments:
              to: ref('stg_customers')   # …must exist in the PARENT model…
              field: customer_id         # …in this column
```

It compiles to roughly:

```sql
select child.customer_id
from main.stg_orders as child
left join main.stg_customers as parent on parent.customer_id = child.customer_id
where child.customer_id is not null
  and parent.customer_id is null          -- an orphan
```

## Why it matters

Orphans make joins **lie quietly**:

- An **inner join** drops the orphaned rows: an order for a deleted customer vanishes from
  `customer_orders` and from revenue.
- A **left join** keeps them with null attributes: a "customer" with no name or country turns up in
  every breakdown.

Either way the totals stop matching the source, and nobody gets an error. One test per foreign key
catches it at the layer where it first appears.

## How it works

### Direction matters

The test is **one-way**: every child must have a parent. A parent with no children (a customer who
has never ordered) is perfectly fine, and doesn't fail.

```text
stg_orders.customer_id ──must exist in──▶ stg_customers.customer_id
```

So the test always goes on the **child** side, the "many" side of the join.

### Nulls aren't orphans

A null `customer_id` passes `relationships` (it's excluded, just like in `unique`). If the key is
mandatory, add `not_null` as well. Most foreign keys need both.

### `to:` is a ref, in quotes

`to: ref('stg_customers')` is a string that dbt renders. It also adds `stg_customers` as a
dependency of the test, so `dbt build` waits for the parent to be built before testing. For a source,
use `to: source('shop', 'customers')`.

### Mapping the foreign keys

Draw the joins your models actually make:

| child | → parent |
|---|---|
| `stg_orders.customer_id` | `stg_customers.customer_id` |
| `stg_payments.order_id` | `stg_orders.order_id` |
| `stg_order_items.order_id` | `stg_orders.order_id` |
| `stg_order_items.product_id` | `stg_products.product_id` |

### A failure is a question

An orphan isn't necessarily *your* bug. Often the source system deleted a parent and kept the
children. You can't fix that in dbt, but you can decide how loudly to be told: an error, a warning,
or a threshold (lesson 3.6).

## Common mistakes

- **Putting the test on the parent**, pointing at the child: it then fails for every customer who
  never ordered.
- **Forgetting `not_null`**: nulls pass `relationships`.
- **An unquoted `to: ref(...)`**: it works, but quote it anyway in case it ever contains a colon.
- **Testing only staging**: fine as a start, but marts that join on a key deserve the test too.

## Key takeaways

- Warehouses don't enforce foreign keys. `relationships` tests them.
- On the child column: `to: ref('parent')`, `field: parent_key`.
- It's one-way: children need parents, not the other way round.
- Pair it with `not_null` when the key is mandatory.

## Knowledge check

1. A customer has never placed an order. Does `relationships` on stg_orders.customer_id fail?
   - [ ] Yes, the customer has no orders
   - [x] No: the test only checks that every order's customer exists
   > It's one-way, from child to parent. Parents without children are fine.

2. Where does the relationships test for "every payment belongs to an order" go?
   - [x] On stg_payments.order_id, with `to: ref('stg_orders')`
   - [ ] On stg_orders.order_id, with `to: ref('stg_payments')`
   - [ ] On both, to be safe
   > On the child (payments), pointing to the parent (orders).

3. An order has `customer_id = null`. What does relationships report?
   - [ ] A failure
   - [x] Nothing: nulls are excluded, which is why you also add not_null
   > relationships ignores nulls, so not_null is a separate rule.
