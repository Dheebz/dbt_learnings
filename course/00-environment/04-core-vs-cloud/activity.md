# Activity: Pin your dbt toolchain

## Objective

Write `workspace/shopflow/requirements.txt` so that anyone (a colleague, CI, the Docker image
you'll build in lesson 0.6) installs **exactly** the dbt this course uses.

## Instructions

1. Find the versions the lab runs:

   ```bash
   dbt --version
   ```

   Note the **Core** version and the **duckdb** plugin version. (You'll also see the v2
   banner from this lesson. That's expected.)

2. Edit `workspace/shopflow/requirements.txt` (a starter is there) so it contains:
   - `dbt-core`, pinned exactly to the Core version you saw,
   - `dbt-duckdb`, pinned exactly to the plugin version you saw.

3. Don't add the `dbt` package (that's v2) or `dbt-cloud`-anything. Comments (`# ...`) are fine.

## Expected outcome

Two exact pins that match the lab's toolchain and resolve to an installable set of packages.

## Validation

- **Run checks** reads your requirements: exact `==` pins, the right packages, matching versions.
- **Submit** asks `uv` to resolve your requirements for Python 3.13, the same resolution
  `pip install -r requirements.txt` would do, and checks the result really contains
  dbt-core 1.12.8 and dbt-duckdb 1.12.0.
