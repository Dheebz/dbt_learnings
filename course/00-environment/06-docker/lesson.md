# Lesson 0.6: Running dbt with Docker

## Learning objectives

- Why teams run dbt in containers, even when it installs fine with pip.
- How to write a small, cache-friendly **Dockerfile** for dbt.
- How **Docker Compose** wires the container to your project files and warehouse.

## The concept

A Docker **image** is a frozen filesystem: an OS, Python, and exactly your pinned dbt. A
**container** is a running instance of it. If dbt works in the image on your laptop, it
works identically in CI, on a colleague's Windows machine, and in Airflow or Kubernetes in
production.

mise (lesson 0.5) pins your *development* toolchain. Docker packages a *runtime* you can ship.
Most teams use both.

## Why it matters

- **Production parity.** Orchestrators (Airflow's `KubernetesPodOperator`, Dagster, ECS,
  Cloud Run, GitHub Actions) run containers. Your dbt image *is* the deployable artefact.
- **Zero host setup.** Docker is the only requirement: no Python, no venv.
- **Isolation.** Projects with different dbt versions never collide.

## How it works

### The Dockerfile

```dockerfile
FROM python:3.13-slim                      # pinned base image, not :latest

ENV PYTHONUNBUFFERED=1 \
    DBT_SEND_ANONYMOUS_USAGE_STATS=False

RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*            # dbt needs git (dbt deps; dbt debug checks it)

WORKDIR /usr/app/shopflow

COPY requirements.txt .                    # ① copy ONLY the pins…
RUN pip install --no-cache-dir -r requirements.txt   # ② …so this slow layer is cached

ENTRYPOINT ["dbt"]                         # the container IS the dbt command
CMD ["--help"]
```

**Layer caching** is why `requirements.txt` is copied on its own. Docker reuses a layer if
its inputs haven't changed, so editing a model never triggers a reinstall. Only changing
the pins does.

We **don't** `COPY` the models in. For development we *mount* the project instead, so your
edits are visible to the container immediately. (A production image would `COPY . .`.)

### compose.yaml

```yaml
services:
  dbt:
    build: .                          # build ./Dockerfile
    image: shopflow-dbt:1.12.8        # name the image (tag = dbt version)
    working_dir: /usr/app/shopflow
    environment:
      DBT_PROFILES_DIR: /usr/app/shopflow
    volumes:
      - ./:/usr/app/shopflow            # host project → container
      - ../warehouse:/usr/app/warehouse # host warehouse folder → container
```

Then:

```bash
docker compose build              # build the image (first time ~20s, then cached)
docker compose run --rm dbt --version
docker compose run --rm dbt debug # args after the service name go to the ENTRYPOINT
```

`--rm` removes the container when the command finishes. It's a one-shot command, not a
server.

### "Where's the database container?"

With **Postgres**, Compose would also start the database:

```yaml
services:
  postgres:
    image: postgres:17
    environment: { POSTGRES_PASSWORD: dev }
    ports: ["5432:5432"]
  dbt:
    build: .
    depends_on: [postgres]
```

**DuckDB is different: it's an in-process database.** There's no server to start. The
"database" is the file `warehouse/shopflow.duckdb`, and dbt opens it directly. So in our
Compose file the warehouse is a **mounted volume**, not a service. Host and container share
the same file, which is why both mount layouts must keep the same relative path
`../warehouse/shopflow.duckdb` (you'll use it in lesson 0.7).

## Common mistakes

- **`FROM python:latest`.** Your image changes under you. Pin the tag.
- **`COPY . .` before `pip install`.** Every code edit reinstalls dbt. Copy requirements first.
- **No `.dockerignore`.** Your host `.venv/` (hundreds of MB, wrong OS) gets sent to the
  build context. Ignore `.venv/`, `target/`, `logs/`.
- **Forgetting git.** `-slim` images don't include it, but dbt does: `dbt deps` clones
  packages with it, and `dbt debug` fails its checks without it.
- **Two writers on one DuckDB file.** DuckDB allows one writing process at a time. Don't run
  dbt in the container while a `duckdb` shell holds the file open.

## Key takeaways

- The Dockerfile pins the runtime: base image + `requirements.txt` + `ENTRYPOINT ["dbt"]`.
- Copy dependency files first for fast, cached rebuilds.
- Compose mounts the project and warehouse. DuckDB needs no database container.

## Knowledge check

1. Why copy `requirements.txt` before the rest of the project?
   - [ ] Docker requires it
   - [x] So the slow pip-install layer stays cached when only models change
   - [ ] To make the image smaller
   > Docker caches layers by their inputs; isolating the pins means code edits don't trigger a reinstall.

2. With `ENTRYPOINT ["dbt"]`, what does `docker compose run --rm dbt debug` execute?
   - [ ] `debug`
   - [x] `dbt debug`
   - [ ] `docker debug`
   > Arguments after the service name are appended to the entrypoint.

3. Why does our compose.yaml have no database service?
   - [ ] DuckDB runs in a separate VM
   - [x] DuckDB is in-process: the database is a file that dbt opens directly
   - [ ] Docker can't run databases
   > DuckDB has no server. We mount the warehouse folder so the container can open the same file.
