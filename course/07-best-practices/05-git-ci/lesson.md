# Lesson 7.5: Git workflows and CI

## Learning objectives

- What belongs in a dbt project's repository, and what doesn't.
- The branch, pull request, review and merge workflow for dbt changes.
- Slim CI with `state:modified+`, so a pull request builds only what it changed.

## The concept

A dbt project is code, so it lives in Git like any code. Every change follows the same path:

```
main ──●──────────────────────●── (production runs from main)
        \                    /
         ●── fix-revenue ──●   branch → commit → pull request → CI → review → merge
```

1. **Branch** from `main`: `git switch -c fix-revenue`.
2. **Change and build** in your own dev target (`dbt build --select ...`).
3. **Commit** and push, and open a **pull request**.
4. **CI** builds and tests what you changed, in a clean, separate schema.
5. A teammate **reviews** the SQL, the tests and the CI result.
6. **Merge** to `main`. Production picks it up on its next run.

## Why it matters

Without this, "who changed revenue_by_status, and why?" has no answer, and a broken model reaches the
dashboard before anyone has read it. With it, every change is reviewed, tested and reversible:
`git revert` undoes a bad merge.

## How it works

### What goes in the repository

| Commit | Never commit |
|---|---|
| `dbt_project.yml`, `selectors.yml`, `packages.yml` | `target/`: dbt rebuilds it every run |
| `models/`, `macros/`, `tests/`, `seeds/`, `snapshots/`, `analyses/` | `dbt_packages/`: `dbt deps` installs it |
| `requirements.txt`, `mise.toml`, `Dockerfile` | `logs/`, `.venv/` |
| `profiles.yml`, **only** if it has no secrets (use `env_var()`) | `.env`, passwords, keys |
| | the warehouse itself (`*.duckdb`), saved artifacts (`last_run/`) |

`.gitignore` only affects files Git isn't tracking **yet**. If `target/` was committed before the rule
existed, remove it from the index: `git rm -r --cached target/`.

### Slim CI: build only what changed

A full `dbt build` on every pull request is slow on a big project, and mostly rebuilds things
the pull request didn't touch. **State comparison** fixes that. dbt compares your project with
production's `manifest.json`:

```bash
dbt build --select state:modified+ --state prod_artifacts
```

- `state:modified` selects nodes whose SQL, config or properties differ from the manifest in
  `--state`. New nodes count as modified.
- `+` adds everything downstream, because a change to `stg_products` can break `product_sales`.

Production saves its manifest after each run, and CI downloads it into `prod_artifacts/`. Saved as a
selector, the CI command is short and reviewed like any code:

```yaml
- name: ci
  definition:
    method: state
    value: modified
    children: true
```

```bash
dbt build --selector ci --state prod_artifacts --defer
```

`--defer` means that a parent CI didn't build (say `stg_customers`, unchanged) is read from production's
table instead. CI then builds only the changed models and their children, against real data.

### Commit messages and pull requests

Say **why**, not just what: "Count refunded orders as returned (finance, 2026-12)" beats "update
model". In the pull request, include what you ran (`dbt build --select ...`) and what changed in the
data.

## Common mistakes

- **Committing `target/`**: noisy diffs, merge conflicts, and stale artifacts.
- **Secrets in `profiles.yml`**: use `env_var('DBT_PASSWORD')` and keep the value outside Git.
- **Working on `main`**: nothing gets reviewed.
- **CI that builds everything**: slow feedback, so people stop waiting for it.
- **Comparing with the wrong state**: `state:modified` is only as good as the manifest you give it.

## Key takeaways

- Commit the project. Never commit what dbt generates, environments or secrets.
- Branch, pull request, CI, review, merge: every change, every time.
- `state:modified+ --state <prod manifest>` builds what changed and everything downstream.
- `--defer` lets CI read unchanged parents from production.

## Knowledge check

1. target/ is already committed. You add it to .gitignore. What happens?
   - [ ] Git removes it from the repository
   - [x] Nothing: it's still tracked until you git rm --cached it
   - [ ] git commit fails
   > .gitignore only affects untracked files.

2. What does state:modified+ select?
   - [ ] Every model, in a faster order
   - [x] Nodes that differ from the --state manifest, and everything downstream of them
   - [ ] Models with new data in their sources
   > It compares code and config with production's manifest. New data is source_status:fresher (lesson 5.5).

3. What does --defer do in CI?
   - [x] Reads unchanged parents from production instead of building them
   - [ ] Postpones failing tests
   - [ ] Runs the build after the review
   > CI builds only what changed, and points everything else at production.
