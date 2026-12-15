# Lesson 0.3: Understanding dbt projects

## Learning objectives

- What a dbt **project** is and the job of each folder in it.
- What `dbt_project.yml` controls, and how a project finds its **profile**.
- How to scaffold a project with `dbt init` and clean it up.

## The concept

A dbt project is just a directory with a `dbt_project.yml` file in it. That file marks the
root, names the project and tells dbt where everything lives. Everything else is plain text:

```text
shopflow/
├── dbt_project.yml    ← the project's identity + configuration (required)
├── models/            ← .sql (and .py) files: each one becomes a table or view
├── seeds/             ← small CSVs dbt can load (Module 5)
├── snapshots/         ← history-tracking definitions (Module 5)
├── tests/             ← custom data tests (Module 3)
├── macros/            ← reusable Jinja functions (Module 4)
├── analyses/          ← SQL you want compiled but never built
└── target/            ← dbt's OUTPUT: compiled SQL, manifest.json. never edit, never commit
```

## Why it matters

Because a project is plain files in a known layout, anyone (and any tool: CI, an IDE,
dbt itself) can understand it. New team members know where to look. Reviews happen in pull
requests. The layout *is* the documentation of how the project is organised.

## How it works: `dbt_project.yml`

```yaml
name: 'shopflow'          # the project's name: lowercase + underscores
version: '1.0.0'
profile: 'shopflow'       # WHICH connection to use: looked up in profiles.yml

model-paths: ["models"]   # where to find each resource type
seed-paths: ["seeds"]
test-paths: ["tests"]
macro-paths: ["macros"]
snapshot-paths: ["snapshots"]
analysis-paths: ["analyses"]

clean-targets: ["target", "dbt_packages"]   # what `dbt clean` deletes

models:
  shopflow:                 # ← must match `name:` above
    +materialized: view     # ← a default for every model in the project
```

Two things to notice:

1. **`profile:` is a pointer, not a connection.** Credentials never go in the project. They
   live in `profiles.yml` (lesson 0.7), so the same code can run against dev and prod.
2. **The `models:` block is a tree of folders.** `models: shopflow: staging:` configures
   `models/staging/`. The `+` prefix marks a *config* rather than a sub-folder.

### Scaffolding with `dbt init`

```bash
cd workspace
dbt init shopflow --skip-profile-setup
```

`dbt init` creates the folders, a `dbt_project.yml`, a `.gitignore` and some example models.
`--skip-profile-setup` stops it from asking interactive connection questions. You'll write
the connection by hand in lesson 0.7, which is the better way to learn what's in it.

> **Where does `dbt` come from?** The lab's `.venv` has dbt Core 1.12 installed, and mise puts
> it on your `PATH` anywhere inside this repo (run `mise activate` once for your shell, or
> prefix commands with `mise exec --`). Check with `dbt --version`.

## Common mistakes

- **Leaving the example models and their config behind.** dbt then warns: *"Configuration
  paths exist in your dbt_project.yml file which do not apply to any resources"*. Unused
  config is noise that hides real warnings.
- **A `models:` key that doesn't match the project name.** `models: my_new_project:` silently
  configures nothing.
- **Committing `target/`.** It's generated output and changes on every run. `dbt init`'s
  `.gitignore` already excludes it.
- **Editing files in `target/`.** They're overwritten on the next run.

## Key takeaways

- A dbt project = a folder with `dbt_project.yml` + conventionally named sub-folders.
- `profile:` names a connection defined elsewhere. No credentials in the project.
- `models: <project_name>: <folder>: +config: value` sets defaults by folder.

## Knowledge check

1. Which file marks a directory as a dbt project?
   - [ ] profiles.yml
   - [x] dbt_project.yml
   - [ ] models/schema.yml
   > dbt looks for dbt_project.yml to find the project root. profiles.yml holds connections, not the project.

2. What does `profile: 'shopflow'` in dbt_project.yml do?
   - [ ] Stores the database password
   - [x] Names which connection profile (from profiles.yml) to use
   - [ ] Sets the schema models are built into
   > It's a pointer. The actual connection details live in profiles.yml, outside the project's code.

3. What does the `+` in `+materialized: view` mean?
   - [x] It's a config value, not the name of a sub-folder
   - [ ] It adds to the existing materialisation
   - [ ] It makes the setting required
   > Under `models:`, keys are folder names unless prefixed with `+`, which marks a config.
