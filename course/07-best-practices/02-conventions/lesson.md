# Lesson 7.2: Folder and naming conventions

## Learning objectives

- ShopFlow's conventions: folders by layer, `stg_` and `int_` prefixes, one properties file per folder.
- Which model dependencies the conventions protect.
- How to audit a whole project, and fix what the audit finds.

## The concept

By now ShopFlow has 20-odd models, two snapshots, a seed, macros and tests. Nobody remembers where
everything is. Conventions mean they don't have to:

```
models/
├── staging/                       one folder per layer
│   ├── _sources.yml               sources, described once
│   ├── _staging__models.yml       one properties file per folder: _<folder>__models.yml
│   ├── stg_customers.sql          stg_<source table>
│   └── stg_orders.sql
├── intermediate/
│   ├── _intermediate__models.yml
│   └── int_orders.sql             int_<what it produces>
└── marts/
    ├── _marts__models.yml
    ├── customer_orders.sql        named for the business: what one row is
    └── revenue_by_status.sql
```

| Convention | So that |
|---|---|
| Folders by layer | configuration applies by folder (lesson 2.2), and `--select models/staging` works |
| `stg_` and `int_` prefixes | a model's name tells you its layer, even in a `ref()` |
| Marts named for the business | people find `customer_orders` without knowing how it's built |
| Lowercase `snake_case` | model names are table names, and quoting is never needed |
| One properties file per folder, `_<folder>__models.yml` | the underscore sorts it first, and descriptions are always in the same place |
| Every model described | the docs site (lesson 7.4) has no blank pages |

Many teams also prefix marts: `fct_orders` for **facts** (events: one row per order, payment) and
`dim_customers` for **dimensions** (things: one row per customer, product). ShopFlow names marts for
what a row is instead. Either works. Pick one and apply it everywhere.

## Why it matters

Conventions only help if they're **true everywhere**. One `staging/returned_orders.sql` that joins
two raw tables, and "staging is one-to-one with sources" is no longer something you can rely on.
So teams check conventions automatically, in CI, on every change.

## How it works

### The dependency rules, again

From lesson 7.1: only staging reads sources, staging reads **exactly one** source, and nothing reads
backwards. Conventions make breaking them visible: a `source()` in a file under `marts/` stands out
in review.

### Auditing a project

dbt's manifest knows every model's name, path, description and parents, so conventions can be
checked with code. The lab's checks for this lesson do exactly that.

In a real project, the **dbt-project-evaluator** package does the same and more: it builds models
that list every violation (undocumented models, sources read by marts, missing primary-key tests,
"fanouts", and so on), and its tests fail CI when there are any. Install it with `dbt deps` like any
package.

You can audit by hand with selection too:

```bash
dbt ls --select models/staging                         # everything in staging
dbt ls --select "models/marts" --output json --output-keys "name depends_on"
```

### Moving a model

A model's name is its file name, and its folder sets its config and layer. To move one:

1. Move the file (`git mv` keeps its history).
2. Point it at the right parents: `ref()` the staging or intermediate models instead of `source()`.
3. Describe it in the new folder's properties file.
4. `dbt build --select returned_orders+`. Its table name doesn't change, so its users don't notice.

## Common mistakes

- **Putting a model wherever it was first written.** Moving a file later is cheap.
- **Re-cleaning raw data in a mart** (`lower(status)`, `trim(email)`), because it read the source
  directly. Staging already does that, once.
- **"We'll document it later."** Later never comes. Make descriptions part of "done".
- **Conventions written in a wiki but never checked.** Automate them.

## Key takeaways

- Folders by layer, `stg_` and `int_` prefixes, business names for marts, lowercase snake_case.
- One `_<folder>__models.yml` per folder, and every model described.
- Only staging reads sources, each staging model exactly one.
- Check conventions automatically: the manifest, or dbt-project-evaluator.

## Knowledge check

1. A model joins orders to customers for the returns team. Where does it belong?
   - [ ] models/staging
   - [ ] models/intermediate
   - [x] models/marts
   > It serves people and combines tables, so it's a mart.

2. Why prefix staging models with stg_?
   - [x] So a model's layer is obvious from its name, even inside a ref()
   - [ ] dbt requires it
   - [ ] So they build first
   > dbt doesn't care about names. People reading the code do.

3. What does dbt-project-evaluator do?
   - [ ] Formats your SQL
   - [x] Finds models that break modelling and documentation conventions
   - [ ] Measures how long models take to build
   > It turns conventions into models and tests, so CI can enforce them.
