# Activity: ShopFlow under version control

## Objective

Put ShopFlow under version control properly, then give CI a selector that builds only what a change
affects.

## Instructions

1. Extend `.gitignore` (dbt init created one in lesson 0.3). It should ignore `target/`, `logs/`,
   `dbt_packages/`, `.venv/`, `.env`, `.user.yml`, and the saved-state folders `last_run/` and
   `prod_artifacts/`.
2. Make `shopflow` a repository and commit it:

   ```bash
   cd workspace/shopflow
   git init -b main
   git status --ignored          # check nothing generated is about to be committed
   git add -A
   git commit -m "ShopFlow dbt project"
   ```

   (If Git asks who you are: `git config user.name "..."` and `git config user.email "..."`.)
3. Add a `ci` selector to `selectors.yml`, with a description: `method: state`, `value: modified`,
   `children: true`.
4. Try it. Save a "production" manifest, make a change on a branch, and see what CI would build:

   ```bash
   dbt parse && mkdir -p prod_artifacts && cp target/manifest.json prod_artifacts/
   git switch -c tidy-products
   echo "-- reviewed" >> models/staging/stg_products.sql
   dbt ls --selector ci --state prod_artifacts --resource-type model
   ```

   Then undo the experiment: `git switch main`, `git branch -D tidy-products`, and
   `git restore models/staging/stg_products.sql` if it's still changed.

## Files

- `workspace/shopflow/.gitignore`
- `workspace/shopflow/selectors.yml`

## Expected outcome

`git ls-files` lists the project's files and nothing from `target/` or `logs/`. The `ci` selector picks
`stg_products` and the models built from it.

## Validation

- **Run checks**: `shopflow` is its own repository with a commit; `.gitignore` covers build output,
  environments and saved state; the project is committed and nothing generated is; `ci` is defined.
- **Submit**: the grader saves a manifest. With no changes, `ci` selects nothing. After a change to
  `stg_products`, it selects exactly `stg_products+`.
