# Lesson 0.7: Connecting dbt to a local database

## Learning objectives

- How dbt finds its connection: **profiles**, **targets** and **outputs**.
- How to configure the **DuckDB** adapter.
- How to verify a connection with `dbt debug`, and why that's not enough on its own.

## The concept

Your project says *what* to build. A **profile** says *where*. Profiles live in
`profiles.yml`, deliberately separate from `dbt_project.yml`, because connection details
differ per person and per environment while the code doesn't.

```yaml
shopflow:                 # ① profile name: matches `profile: 'shopflow'` in dbt_project.yml
  target: dev             # ② the default target (override with --target prod)
  outputs:
    dev:                  # ③ one output per environment
      type: duckdb        # ④ which adapter to use (needs dbt-duckdb installed)
      path: ../warehouse/shopflow.duckdb
      threads: 4          # ⑤ how many models dbt may build in parallel
```

## Why it matters

The same project can build into your laptop's DuckDB file, a CI database, and production,
just by switching **target**:

```yaml
shopflow:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: ../warehouse/shopflow.duckdb
    ci:
      type: duckdb
      path: ":memory:"            # throwaway in-memory warehouse
    prod:
      type: snowflake             # a different adapter entirely
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      password: "{{ env_var('SNOWFLAKE_PASSWORD') }}"   # secrets from the environment, never in Git
```

```bash
dbt run                 # uses target: dev
dbt run --target ci
```

## How it works

### Where dbt looks for profiles.yml

In order: the `--profiles-dir` flag → the `DBT_PROFILES_DIR` env var → **the current
directory** → `~/.dbt/`. We keep `profiles.yml` in the project folder, which is simple and
self-contained. That's fine for DuckDB because there are no secrets. With a cloud warehouse
you'd use `env_var()` for credentials, as above.

### DuckDB's `path`

`path` is the database **file**. A relative path is resolved against the directory you run
dbt from (`workspace/shopflow/`), so `../warehouse/shopflow.duckdb` points at
`workspace/warehouse/shopflow.duckdb`. The same relative path works inside your Docker
container, because Compose mounts the folders in the same layout.

### `dbt debug`

```bash
dbt debug
```

It checks the installation, finds `dbt_project.yml` and `profiles.yml`, and opens a
connection:

```text
  profiles.yml file [OK found and valid]
  dbt_project.yml file [OK found and valid]
  ...
  Connection test: [OK connection ok]
All checks passed!
```

### The DuckDB trap ⚠️

A wrong `path` fails in one of two ways:

- **The folder doesn't exist** (`path: warehouse/shopflow.duckdb` from inside the project):
  `dbt debug` fails with `IO Error: Cannot open file … No such file or directory`. That one
  is easy to spot.
- **The folder exists but the file doesn't** (e.g. `path: shopflow.duckdb`): DuckDB quietly
  **creates a brand-new empty database** there, and `dbt debug` says *All checks passed*.
  Connected, yes, but to the wrong, empty warehouse. Your first query fails with
  `schema "raw" does not exist`.

So always confirm you can see real data:

```bash
dbt show --inline "select count(*) from raw.orders"
```

`dbt show` runs a query through dbt's connection and previews the result. You should see 400.

## Common mistakes

- **Profile name mismatch.** `profile: 'shopflow'` but `profiles.yml` says `shop_flow:` →
  *"Could not find profile named 'shopflow'"*.
- **`target:` naming an output that doesn't exist.**
- **Indentation.** `outputs` must be *inside* the profile, and `dev` inside `outputs`.
- **Absolute paths** (`/Users/you/...`). They break for teammates and in Docker.
- **Trusting `dbt debug` alone** with DuckDB (see the trap above).

## Key takeaways

- profile → target → output. The project's `profile:` key picks the profile.
- Credentials and paths live in `profiles.yml`, outside your models. Use `env_var()` for secrets.
- Verify with `dbt debug` **and** a real query (`dbt show --inline ...`).

## Knowledge check

1. dbt_project.yml says `profile: 'shopflow'`. What must exist in profiles.yml?
   - [ ] A key called `default`
   - [x] A top-level key called `shopflow`
   - [ ] A key called `dev`
   > The project's profile name is looked up as a top-level key in profiles.yml.

2. How do you build into a different environment without changing code?
   - [ ] Edit every model's config
   - [x] Run with `--target <name>` (or change the profile's default `target:`)
   - [ ] Create a second dbt project
   > Targets are environments. Same code, different output.

3. `dbt debug` passes but `select * from raw.orders` fails with "table does not exist". Most likely?
   - [ ] dbt-duckdb isn't installed
   - [x] `path` points at the wrong file, so DuckDB created a new empty database
   - [ ] threads is too high
   > DuckDB happily creates a new file at any path, so a wrong path still "connects".
