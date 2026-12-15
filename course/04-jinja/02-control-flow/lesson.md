# Lesson 4.2: Control flow and loops

## Learning objectives

- `{% if %}`, `{% elif %}` and `{% else %}`: choosing what SQL to write.
- `{% for %}` loops, and the `loop` variable (`loop.first`, `loop.last`, `loop.index`).
- Generating repetitive SQL, such as a pivot, from a single list.

## The concept

Jinja has the control flow you'd expect from a programming language, but remember what it
controls: **which SQL text gets written**. Not which rows are returned.

```sql
{% if target.name == 'dev' %}
    where order_date >= current_date - interval 90 day    {# only written in dev #}
{% endif %}
```

```sql
{% for method in ['card', 'paypal'] %}
    sum(case when payment_method = '{{ method }}' then amount end) as {{ method }}_amount,
{% endfor %}
```

compiles to:

```sql
    sum(case when payment_method = 'card' then amount end) as card_amount,
    sum(case when payment_method = 'paypal' then amount end) as paypal_amount,
```

## Why it matters

Pivots, "one column per category", the same filter on ten columns, unioning twelve monthly
tables: SQL makes you **repeat yourself**, and repeated code drifts. Someone adds `apple_pay` to
one `case` and forgets the other three. With a loop, the list exists **once**, and the SQL is
generated from it.

## How it works

### if / elif / else

```sql
{% if target.name == 'prod' %}
    {# … #}
{% elif target.name == 'ci' %}
    {# … #}
{% else %}
    {# … #}
{% endif %}
```

Conditions use Python-ish operators: `==`, `!=`, `<`, `and`, `or`, `not`, `in`
(`{% if method in ['card', 'paypal'] %}`).

### for loops

```sql
{% for method in payment_methods %} … {% endfor %}
{% for key, value in some_dict.items() %} … {% endfor %}
```

Inside a loop, `loop` tells you where you are:

| | |
|---|---|
| `loop.index` | 1, 2, 3, … |
| `loop.index0` | 0, 1, 2, … |
| `loop.first` | true on the first item |
| `loop.last` | true on the last item |
| `loop.length` | how many items in total |

### The comma problem

Generated lists need commas *between* items, not after the last one:

```sql
greatest({% for m in methods %}{{ m }}_amount{% if not loop.last %}, {% endif %}{% endfor %})
→ greatest(card_amount, paypal_amount, gift_card_amount, bank_transfer_amount)
```

The alternative is to always write a trailing comma and follow the loop with a fixed column:

```sql
select
    order_id,
    {% for m in methods %}
    sum(…) as {{ m }}_amount,          {# always a comma… #}
    {% endfor %}
    sum(amount) as total_amount        {# …because this always follows #}
```

(DuckDB, Snowflake and BigQuery forgive a trailing comma in a `select` list; Postgres and
Redshift don't. Write portable SQL.)

### Loops don't scope `set`

A `{% set %}` inside a loop doesn't change the variable outside it. To build something up across
iterations, use a list and `.append()` (`{% do my_list.append(x) %}`), or `loop`'s helpers.

### Where does the list come from?

Here, a `{% set %}` at the top of the model. In lesson 4.4 it moves to a project variable, and in
lesson 4.5 into a reusable macro.

## Common mistakes

- **Expecting Jinja to loop over rows.** It loops over a *compile-time* list. To loop over data,
  write SQL (or see `run_query` in lesson 4.6).
- **Trailing commas** before `from` or `)`.
- **Missing SQL quotes**: `payment_method = {{ method }}` compiles to `payment_method = card`, a
  column reference.
- **Forgetting `{% endif %}` / `{% endfor %}`**: dbt reports `Unexpected end of template`.
- **Never reading the compiled SQL.** It's the only way to see what you actually wrote.

## Key takeaways

- `if`/`for` decide which SQL is written, once, at compile time.
- Keep the list in one place and generate the repetitive SQL from it.
- `loop.last` (or a fixed final column) solves the comma problem.
- Always check `target/compiled/…` after changing a loop.

## Knowledge check

1. `{% for m in ['a', 'b', 'c'] %}{{ m }}{% if not loop.last %},{% endif %}{% endfor %}` compiles to…
   - [ ] `a,b,c,`
   - [x] `a,b,c`
   - [ ] `abc`
   > The comma is written after every item except the last.

2. When does a `{% for %}` loop in a model run?
   - [x] Once, when dbt compiles the model
   - [ ] Once per row in the result
   - [ ] Every time someone queries the model
   > Jinja runs at compile time and produces SQL text; the warehouse never sees the loop.

3. `{% if target.name == 'dev' %} limit 100 {% endif %}`. What does the prod build get?
   - [ ] `limit 100`
   - [x] Nothing: that text isn't written
   - [ ] An error
   > The condition is false in prod, so the text inside the block is not rendered.
