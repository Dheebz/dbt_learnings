# Lesson 4.4: Using var()

## Learning objectives

- **Project variables**: declared in `dbt_project.yml`, read with `var()`.
- Defaults, and overriding variables for one run with `--vars`.
- When a value belongs in a var, a macro, a seed or an `env_var`.

## The concept

A **variable** is a named value the whole project can read:

```yaml
# dbt_project.yml
vars:
  payment_methods: ["card", "paypal", "gift_card", "bank_transfer"]
  excluded_order_statuses: ["cancelled"]
```

```sql
{% for method in var('payment_methods') %} … {% endfor %}
```

and it can be overridden for a single run, without touching any file:

```bash
dbt run --select product_sales --vars '{excluded_order_statuses: [cancelled, returned]}'
```

## Why it matters

Some values are **decisions**, not logic: which payment methods exist, which statuses count as a
sale, which date the reporting year starts. Buried in a model, they're invisible and get copied.
As project variables they are:

- **in one place**, next to the rest of the project's configuration;
- **visible in code review**: "we now exclude returned orders" is a one-line diff;
- **overridable per run**, for a backfill, a what-if, or a CI job.

## How it works

### Declaring

Top-level `vars:` in `dbt_project.yml`. Values can be any YAML: strings, numbers, lists, mappings.
You can also scope variables to one package (`vars: {shopflow: {…}}`), which matters once you
install packages that read their own variables.

### Reading

```sql
{{ var('payment_methods') }}                 {# required: fails if not defined #}
{{ var('reporting_start', '2025-01-01') }}   {# with a default #}
```

A missing variable with no default stops compilation:
`Required var 'payment_methods' not found in config`.

### Overriding

```bash
dbt build --vars '{excluded_order_statuses: [cancelled, returned]}'
dbt build --vars 'reporting_start: 2025-06-01'
```

`--vars` takes YAML (lesson 2.1 applies). It wins over `dbt_project.yml`, which wins over the
default in `var()`.

### Lists into SQL: quoting again

A var holds **values**; your SQL needs **literals**. To turn a list into `('cancelled', 'returned')`,
quote each item:

```sql
where status not in (
    {%- for s in var('excluded_order_statuses') %}
    '{{ s }}'{% if not loop.last %},{% endif %}
    {%- endfor %}
)
```

(`'{{ var("x") | join("', '") }}'` also works, but it's harder to read.)

### var, macro, seed or env_var?

| The value is… | Use |
|---|---|
| a small business decision that rarely changes | **`var`** |
| a reusable piece of *logic* | **macro** (lesson 4.3) |
| a lookup *table* (country names, VAT rates) | **seed** (Module 5) |
| a secret, or different per machine or environment | **`env_var('NAME')`**, never committed |

## Common mistakes

- **Putting secrets in `vars`**: `dbt_project.yml` is committed. Use `env_var()` and environment variables.
- **Forgetting SQL quotes** around string values when writing them into SQL.
- **A typo in the variable name**, so `var()` fails (or silently uses its default).
- **Different values in different places**: if a test or doc mentions the list too, derive it
  from the same var.
- **Using vars for big lists.** Forty country codes belong in a seed.

## Key takeaways

- Declare in `vars:` in `dbt_project.yml`; read with `var('name', default)`.
- `--vars` overrides for a single run: command line > project > default.
- Vars are for business decisions; macros for logic; seeds for tables; `env_var` for secrets.
- Quote list items when you write them into SQL.

## Knowledge check

1. dbt_project.yml sets `excluded_order_statuses: [cancelled]`, and you run with `--vars '{excluded_order_statuses: [cancelled, returned]}'`. Which value is used?
   - [ ] [cancelled]
   - [x] [cancelled, returned]
   - [ ] dbt errors on the conflict
   > Command-line vars override the project's values for that run.

2. Where should a database password go?
   - [ ] vars in dbt_project.yml
   - [ ] A seed
   - [x] An environment variable, read with env_var()
   > dbt_project.yml is committed to Git. Secrets come from the environment.

3. `{{ var('region') }}` with no `region` var defined and no default. What happens?
   - [ ] It renders as an empty string
   - [x] Compilation fails: required var not found
   - [ ] It renders as None
   > var() without a default requires the variable to exist.
