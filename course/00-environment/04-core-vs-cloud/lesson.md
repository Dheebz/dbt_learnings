# Lesson 0.4: dbt Core vs dbt Cloud (and v1 vs v2)

## Learning objectives

- The difference between **dbt Core**, **dbt Cloud** and the newer **dbt v2** engine.
- What a dbt **adapter** is, and why you always install one.
- Why you pin exact versions, and how to do it.

## The concept

"dbt" names a few different things:

| | What it is | Cost | Used in this course |
|---|---|---|---|
| **dbt Core** (v1) | The open-source Python CLI: `pip install dbt-core`. Compiles and runs your project. | free | ✅ yes, 1.12 |
| **dbt Cloud** (now marketed as the *dbt platform*) | dbt Labs' hosted SaaS: browser IDE, job scheduler, CI, hosted docs, semantic layer. Runs your project for you. | paid tiers | ❌ explained, not used |
| **dbt v2** | dbt Labs' next-generation engine. Since late 2026 it's the default for *new* installations. | free CLI | ❌ explained, not used |

**Your project files are the same in all of them.** Models, YAML, Jinja and tests are
portable. What differs is *who runs dbt* (your machine or dbt Labs' servers) and *which engine*.

### Why this course uses dbt Core v1

When you run `dbt --version`, dbt Core 1.12 tells you so itself:

```text
dbt v2 is available, and is the default for new installations. This is dbt Core v1.
```

We deliberately stay on Core v1 with the `dbt-duckdb` adapter because:

- It runs **fully locally** with no account. That's ideal for learning, and how many teams run
  dbt in CI and in Airflow/Dagster.
- `dbt-duckdb` supports **Python models** (Module 6). dbt v2 bundles its own DuckDB adapter,
  but it doesn't document Python-model support for it. Adapter capabilities really do differ.
- Everything you learn (models, `ref`, sources, tests, Jinja, YAML) transfers directly to
  v2 and to dbt Cloud.

> **Rule of thumb:** when you read dbt docs, check which product and version a page is about.
> Features marked *"dbt Cloud only"* or *"v2 only"* won't exist in your local Core install.

## How it works: core + adapter

dbt Core itself knows nothing about any particular database. An **adapter** plugin teaches it
your warehouse's SQL dialect and how to connect:

```text
dbt-core  +  dbt-duckdb     → DuckDB      (this course)
dbt-core  +  dbt-postgres   → Postgres
dbt-core  +  dbt-snowflake  → Snowflake
dbt-core  +  dbt-bigquery   → BigQuery
```

So you always install **two** packages, and pin both:

```text
# requirements.txt
dbt-core==1.12.8
dbt-duckdb==1.12.0
```

Why pin *exactly* (`==`) instead of `>=`?

- **Reproducibility.** Your laptop, your colleague's laptop, CI and production all run the
  same dbt. A minor release can change behaviour, add deprecation warnings or change
  generated SQL.
- **Deliberate upgrades.** You bump the pin in a pull request, read the changelog and run
  CI. You don't discover the upgrade when prod breaks.
- **Matching minors.** An adapter's minor version tracks dbt Core's (`1.12.x` with `1.12.x`).

## Common mistakes

- **Installing only `dbt-core`.** `dbt debug` then fails because no adapter can handle
  `type: duckdb`.
- **`pip install dbt`.** That is a different package from `dbt-core`. On PyPI today it installs
  dbt v2, not Core v1. Always name `dbt-core` and your adapter explicitly.
- **Unpinned or loosely pinned requirements** (`dbt-core>=1.0`). Builds differ from machine
  to machine.
- **Following dbt Cloud-only docs locally**, e.g. expecting the Cloud IDE's job scheduler
  or hosted docs in Core.

## Key takeaways

- **Core** = open-source CLI you run. **Cloud** = hosted platform that runs it for you.
  **v2** = the new engine. Project code is portable across them.
- Always install **dbt-core + an adapter**, pinned with `==`, minor versions matching.
- This course: dbt Core **1.12.8** + dbt-duckdb **1.12.0**, chosen for local, free,
  Python-model-capable development.

## Knowledge check

1. What does a dbt adapter (like `dbt-duckdb`) provide?
   - [ ] The dbt Cloud IDE
   - [x] The connection and SQL dialect for a specific warehouse
   - [ ] Extra example models
   > dbt Core is warehouse-agnostic; adapters teach it how to talk to a particular database.

2. Which requirements line best supports reproducible builds?
   - [ ] `dbt-core`
   - [ ] `dbt-core>=1.10`
   - [x] `dbt-core==1.12.8`
   > An exact pin means every environment installs the same version; you upgrade deliberately.

3. A docs page says a feature is "available in dbt Cloud". What should you assume locally?
   - [ ] It works the same in dbt Core
   - [x] It may not exist in dbt Core: check before relying on it
   - [ ] It needs a newer adapter
   > Cloud adds hosted features on top of the same project format. Not everything exists in Core.
