# Activity: Initialise the ShopFlow project

## Objective

Scaffold the dbt project you'll build for the rest of the course, then strip out the example
code so it's a clean starting point.

## Instructions

1. From the repo root, go into the workspace and initialise the project:

   ```bash
   cd workspace
   dbt init shopflow --skip-profile-setup
   ```

2. Explore what was generated: `find shopflow -type f`. Open `shopflow/dbt_project.yml` and
   read it top to bottom.
3. **Delete the example models**: remove the whole `shopflow/models/example/` folder.
4. **Delete their config**: in `dbt_project.yml`, the `models:` block at the bottom still
   configures `example:`. Replace it with a project-wide default, so it reads:

   ```yaml
   models:
     shopflow:
       +materialized: view
   ```

5. Keep `name: 'shopflow'` and `profile: 'shopflow'` exactly as generated.

## Files

```text
workspace/shopflow/dbt_project.yml     ← edit
workspace/shopflow/models/example/     ← delete
```

## Expected outcome

A clean project: the standard folders, a valid `dbt_project.yml` named `shopflow` that points
at the `shopflow` profile, no example models, and no config for folders that don't exist.

## Validation

The checks parse your `dbt_project.yml` and inspect the project layout. You can't run
`dbt parse` yet: dbt needs a connection profile even to parse, and you'll write that in
lesson 0.7.
