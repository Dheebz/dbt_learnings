# Activity: Give ShopFlow its own environment

## Objective

Write `workspace/shopflow/mise.toml` so the project pins its tools, creates its own
virtualenv, and has `deps`, `debug` and `build` tasks. Then use it to install *the project's
own* pinned dbt.

## Instructions

1. Open `workspace/shopflow/mise.toml` (starter provided) and fill in:
   - `[tools]`: `python = "3.13"` and `uv = "0.13.15"`
   - `[env]`: a `_.python.venv` at `.venv` that mise creates automatically
   - `[tasks.deps]`: runs `uv pip install -r requirements.txt`
   - `[tasks.debug]`: runs `dbt debug`
   - `[tasks.build]`: runs `dbt build`
2. Add `.venv/` to `workspace/shopflow/.gitignore`.
3. Try it:

   ```bash
   cd workspace/shopflow
   mise trust
   mise install
   mise run deps            # installs requirements.txt into workspace/shopflow/.venv
   which dbt                # → .../workspace/shopflow/.venv/bin/dbt
   dbt --version
   mise tasks               # your deps/debug/build tasks are listed
   ```

   (`mise run debug` will fail until lesson 0.7 gives dbt a connection. That's expected.)

## Expected outcome

Inside `workspace/shopflow`, `python` is 3.13, `dbt` comes from the project's own `.venv`,
and `mise tasks` lists `deps`, `debug` and `build`.

## Validation

- **Run checks** parses your TOML and checks the pins, the venv and the tasks.
- **Submit** trusts a fresh copy of your project, then has mise create the venv, runs your
  `deps` task, and confirms the resulting `.venv/bin/dbt` is dbt Core 1.12.8. If that works
  on a clean copy, it'll work for your teammates.
