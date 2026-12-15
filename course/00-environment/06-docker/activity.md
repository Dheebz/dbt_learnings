# Activity: Containerise dbt

## Objective

Write a `Dockerfile`, `compose.yaml` and `.dockerignore` for ShopFlow so that
`docker compose run --rm dbt <command>` runs **your pinned dbt** inside a container, with
your project and warehouse mounted.

## Instructions

Work in `workspace/shopflow/` (starters provided for the first two files):

1. **`Dockerfile`**
   - `FROM` an official **pinned** Python 3.13 slim image (`python:3.13-slim`)
   - install **git** with `apt-get` (dbt needs it, and `-slim` images don't have it)
   - a `WORKDIR` of `/usr/app/shopflow`
   - `COPY requirements.txt` then `RUN pip install --no-cache-dir -r requirements.txt`
   - `ENTRYPOINT ["dbt"]`
2. **`compose.yaml`**: one service called **`dbt`** that
   - builds the Dockerfile in this folder,
   - uses `working_dir: /usr/app/shopflow`,
   - mounts `./` at `/usr/app/shopflow` and `../warehouse` at `/usr/app/warehouse`.
3. **`.dockerignore`**: exclude at least `.venv/` and `target/`.
4. Build and try it:

   ```bash
   cd workspace/shopflow
   docker compose config          # validates the file and prints the resolved config
   docker compose build
   docker compose run --rm dbt --version
   ```

## Expected outcome

`docker compose run --rm dbt --version` prints `Core: installed: 1.12.8` and the duckdb
plugin, from inside the container.

## Validation

- **Run checks** reads your Dockerfile, `.dockerignore` and compose file, and runs
  `docker compose config`.
- **Submit** builds the image from a fresh copy of your project and runs
  `dbt --version` in a container. Docker must be running.
