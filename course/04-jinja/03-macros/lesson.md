# Lesson 4.3: dbt macros

## Learning objectives

- What a **macro** is (a reusable Jinja function that returns SQL text) and where macros live.
- Arguments, defaults and **whitespace control** in macro definitions.
- Documenting macros, and calling them from models and from `dbt show`.

## The concept

A macro is a named, reusable piece of Jinja, the way a function is a reusable piece of code:

```sql
-- macros/cents_to_currency.sql
{% macro cents_to_currency(column_name, scale=2) -%}
    cast({{ column_name }} / 100.0 as decimal(12, {{ scale }}))
{%- endmacro %}
```

Call it from any model, test or other macro:

```sql
select {{ cents_to_currency('amount_cents') }} as amount
-- compiles to:
select cast(amount_cents / 100.0 as decimal(12, 2)) as amount
```

The macro **returns text**, the SQL expression, and that text lands where the call was.

## Why it matters

ShopFlow converts cents in three staging models, each with its own `/ 100.0`. That's three places
to get wrong, and they *are* wrong: `/ 100.0` produces a `DOUBLE`, so money has been a float since
Module 1. (Lesson 2.6's contract only fixed it in one mart.) With a macro, the rule lives in one
place: fix it there, and every caller is fixed on the next build.

This is also how dbt itself works. `ref`, `source`, `config`, every materialisation and every
generic test are macros, and packages like `dbt_utils` are mostly collections of macros.

## How it works

### Where macros live

Any `.sql` file under `macro-paths` (`macros/` by default). One file can hold several macros, but
one macro per file, with the file named after it, is easiest to find.

### Arguments and defaults

```sql
{% macro cents_to_currency(column_name, scale=2) %}
```

```sql
{{ cents_to_currency('amount_cents') }}              {# scale = 2 #}
{{ cents_to_currency('amount_cents', 4) }}           {# positional #}
{{ cents_to_currency('amount_cents', scale=4) }}     {# by keyword: clearer #}
```

**Quote column names.** `cents_to_currency('amount_cents')` passes the *string* `amount_cents`,
which the macro writes into the SQL. `cents_to_currency(amount_cents)` passes a Jinja variable
called `amount_cents`, which doesn't exist, so it renders as nothing.

### Whitespace control

Everything between `{% macro %}` and `{% endmacro %}` is returned, **including newlines and
indentation**. A `-` on the inside of a delimiter trims whitespace on that side:

```sql
{% macro cents_to_currency(column_name, scale=2) -%}     {# trim after #}
    cast({{ column_name }} / 100.0 as decimal(12, {{ scale }}))
{%- endmacro %}                                           {# trim before #}
```

Without the dashes, `select {{ cents_to_currency('x') }} as amount` compiles with line breaks in
the middle. That's valid SQL, but ugly to read in `target/compiled`.

### Trying a macro out

You don't need a model to test a macro:

```bash
dbt show --inline "select {{ cents_to_currency('1999') }} as amount"
dbt compile --inline "{{ cents_to_currency('amount_cents', scale=3) }}"
```

### Documenting macros

Macros get properties too, under a `macros:` key in any YAML file in `macros/`:

```yaml
macros:
  - name: cents_to_currency
    description: Converts cents to an exact currency amount (decimal, never float).
    arguments:
      - name: column_name
        type: string
        description: The column holding the amount in cents.
      - name: scale
        type: integer
        description: Decimal places. Defaults to 2.
```

They appear in the docs site under **Macros**. dbt checks these docs against the macro: the
argument names must match its signature, in order, and `type` must be one dbt knows (`string`,
`integer`, `float`, `bool`, `any`, `relation`, `column`, `list[string]`, `dict[string, any]`,
`optional[integer]`, …). Otherwise you get a warning like
`Argument values in the yaml for macro pivot_sum has an invalid type`.

### When *not* to write a macro

Macros hide SQL. A macro that saves three characters, or one that's used once, makes models
harder to read. Good macros encode a **rule** ("money is a 2-dp decimal") or remove real
**repetition**.

## Common mistakes

- **Unquoted column arguments**: `cents_to_currency(amount_cents)` renders the undefined variable
  as empty, and you get a confusing SQL error.
- **Extra whitespace** in the output (no `-%}`): harmless, but noisy.
- **Calling a macro with `{% %}`**: `{% cents_to_currency('x') %}` is an error. Calls that should
  output text use `{{ }}`.
- **Two macros with the same name** in one project: dbt refuses to parse.
- **Over-abstracting**: if a reviewer has to open three macro files to read one model, it's gone too far.

## Key takeaways

- A macro is a reusable Jinja function. It returns SQL text where it's called.
- Live in `macros/`; take arguments with defaults; quote column-name arguments.
- `{%- -%}` controls whitespace in what the macro returns.
- Document macros under `macros:` in YAML, and try them with `dbt show --inline`.

## Knowledge check

1. What does `{{ cents_to_currency('price_cents') }}` put into the compiled SQL?
   - [ ] The converted values
   - [x] The SQL expression `cast(price_cents / 100.0 as decimal(12, 2))`
   - [ ] A call to a stored function
   > A macro returns text. The warehouse computes the values when it runs that text.

2. Why `cents_to_currency('amount_cents')` and not `cents_to_currency(amount_cents)`?
   - [x] Without quotes, Jinja looks up a Jinja variable named amount_cents, which doesn't exist
   - [ ] dbt requires all macro arguments to be strings
   - [ ] Both are the same
   > The argument is the column NAME, written into the SQL. In Jinja, a bare name is a variable.

3. What does the `-` in `{%- endmacro %}` do?
   - [ ] Marks the macro as private
   - [x] Trims the whitespace before the tag from the output
   - [ ] Negates the result
   > Whitespace control: `-` on the inside of a delimiter strips whitespace on that side.
