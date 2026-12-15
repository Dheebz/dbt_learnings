# Lesson 2.2: Understanding dbt_project.yml

## Learning objectives

- What each top-level key in `dbt_project.yml` does.
- How the `models:` block maps **folders** to configs, and how configs inherit down the tree.
- Guard rails: `require-dbt-version`, `flags`, and the unused-config-path warning.

## The concept

`dbt_project.yml` is the one file that makes a folder a dbt project. dbt reads it first, on every
command. It answers three questions:

1. **What is this project?** `name`, `version`, `profile`.
2. **Where are its files?** `model-paths`, `seed-paths`, `test-paths`, … and where outputs go.
3. **How should its resources behave by default?** The `models:`, `seeds:`, `snapshots:`,
   `data_tests:` and `sources:` blocks.

```yaml
name: shopflow                 # the project (and package) name: lowercase + underscores
version: "1.0.0"               # your project's version; informational
profile: shopflow              # which profiles.yml entry to connect with (lesson 0.7)
require-dbt-version: [">=1.12.0", "<2.0.0"]

model-paths: ["models"]        # where to find each kind of file
seed-paths: ["seeds"]
test-paths: ["tests"]
macro-paths: ["macros"]
snapshot-paths: ["snapshots"]
analysis-paths: ["analyses"]
clean-targets: ["target", "dbt_packages"]   # what `dbt clean` deletes

flags:                         # project-wide behaviour switches
  send_anonymous_usage_stats: false

models:                        # default configs for models, by folder
  shopflow:
    +materialized: view
    marts:
      +materialized: table
```

## Why it matters

Configuring in `dbt_project.yml` means configuring **once, by folder**, instead of repeating the
same `{{ config(...) }}` in fifty model files. Add a new model to `models/marts/` and it
automatically becomes a table, gets the `marts` tag and an owner. Nobody has to remember.

## How it works

### Two naming styles

- **Project keys** (top level) are **kebab-case**: `model-paths`, `require-dbt-version`,
  `clean-targets`. Write `require_dbt_version` and dbt ignores it.
- **Config keys** (inside `models:` etc.) are **snake_case** with a `+`: `+materialized`,
  `+persist_docs`, `+tags`.

### The `models:` tree mirrors your folders

```text
models:                    ← resource type
  shopflow:                ← package (your project's name)
    +materialized: view    ← applies to every model in the project…
    staging:               ← …models/staging/**
      +tags: ["staging"]
    marts:                 ← …models/marts/**
      +materialized: table
      +tags: ["marts"]
```

The `+` says "this is a config, not a folder name". Without it, `marts: materialized: table` is read
as a sub-folder called `materialized`.

### Inheritance

Configs flow **down** the tree. A model gets every config from every level above it, and a
deeper level overrides a shallower one. Most configs **replace** (`materialized`), but two of
them **merge**:

| config | deeper level… |
|---|---|
| `materialized`, `schema`, `enabled`, … | replaces the parent's value |
| `tags` | **adds to** the parent's list |
| `meta` | **merges** keys with the parent's dict |

So `+meta: {owner: analytics}` at the project level plus `+meta: {tier: 1}` on `marts:` gives every
mart `{owner: analytics, tier: 1}`.

### Tags: selectors you define

A tag is a label. Once models are tagged by folder, you can select by layer from anywhere:

```bash
dbt ls    --select tag:marts
dbt build --select tag:staging
```

### `require-dbt-version`

```yaml
require-dbt-version: [">=1.12.0", "<2.0.0"]
```

Run this project with dbt 1.9 and it stops immediately with a clear message, rather than failing
in some strange way halfway through a build. It's cheap insurance for a team.

### `flags`

Behaviour switches for the whole project: `send_anonymous_usage_stats`, `partial_parse`,
`warn_error_options`, and the opt-in flags dbt uses to roll out behaviour changes
(`require_…`). These used to live in `profiles.yml`; since dbt 1.8 they belong here.

### The warning to never ignore

```text
[WARNING]: Configuration paths exist in your dbt_project.yml file which do not apply to any resources.
There are 1 unused configuration paths:
- models.shopflow.mart
```

This means a folder key matches nothing: a typo (`mart` vs `marts`), a moved folder, or a missing
`+`. Your config is silently doing **nothing**. Treat it as an error.

## Common mistakes

- **Missing `+`** on a config: it becomes a folder that doesn't exist (and you get the warning).
- **Folder names that don't match** the real directory, including case.
- **snake_case project keys**: `model_paths:` isn't `model-paths:`.
- **Forgetting the package level**: `models: marts: …` instead of `models: shopflow: marts: …`.
- **Putting secrets here.** `dbt_project.yml` is committed to Git. Connection details belong in
  `profiles.yml` (and environment variables).

## Key takeaways

- Top-level keys describe the project (kebab-case); resource blocks set default configs (`+snake_case`).
- `models: <project>: <folder>:` mirrors the folder tree; deeper beats shallower.
- `tags` add up and `meta` merges; everything else is replaced.
- "Unused configuration paths" means your config does nothing. Fix it.

## Knowledge check

1. `models: shopflow: +tags: ["shop"]` and `marts: +tags: ["marts"]`. What are a mart's tags?
   - [ ] `["marts"]`
   - [x] `["shop", "marts"]`
   - [ ] `["shop"]`
   > Tags accumulate down the tree; they don't replace.

2. Which key does dbt actually read?
   - [ ] `require_dbt_version`
   - [x] `require-dbt-version`
   - [ ] `requireDbtVersion`
   > Top-level project keys are kebab-case.

3. dbt warns about the unused configuration path `models.shopflow.mart`. What's the effect?
   - [ ] dbt applies the config to models/marts anyway
   - [x] Those configs are applied to nothing
   - [ ] dbt fails the run
   > No folder is called `mart`, so nothing gets the config. It's only a warning, which is why it's dangerous.
