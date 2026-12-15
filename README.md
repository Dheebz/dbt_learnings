# DBT Learning Lab 🧪

A hands-on, Boot.dev-style course for learning **dbt Core**. Each lesson is a short Markdown
read plus a **practical activity** you solve in real files, in one evolving dbt project,
against a real (local) warehouse. Then it's **graded automatically**.

> **Learn a concept → do the activity → run the checks → submit → unlock the next lesson.**

You build the analytics project for **ShopFlow**, a fictional outdoor-gear shop. You start
from raw, messy e-commerce data and work up to sources, staging models and marts:
`raw → staging → intermediate → marts`.

Everything runs locally and for free: **dbt Core 1.12 + DuckDB**, with Docker only where
the course teaches it. No accounts, no cloud.

---

## Quick start

Needs [mise](https://mise.jdx.dev) and Docker (Docker is needed from lesson 0.6).

```bash
mise trust && mise install   # python 3.13, uv, duckdb CLI 2.0.1, glow
mise run lab                 # → http://localhost:8765   (installs Python deps on first run)
```

Prefer the terminal? Every step works there too:

```bash
mise run lesson:list         # the course + your progress
mise run lesson:start        # copy the current lesson's starter files into workspace/
mise run lesson:read         # read the lesson + activity (glow)
mise run lesson:hint         # reveal the next hint
mise run lesson:check        # fast static checks
mise run lesson:submit       # graded for real on a FRESH warehouse → unlocks the next lesson
```

`start` / `read` / `hint` / `check` / `submit` / `reset` default to your **current** lesson,
or take a lesson number: `mise run lesson:check 1.3`.

> Run `mise activate` for your shell (or prefix commands with `mise exec --`) so `dbt` and
> `duckdb` are on your PATH anywhere in the repo.

## The loop

| Step | Web UI | Terminal |
|---|---|---|
| 📖 **Lesson**: one concept with examples, common mistakes and a knowledge check | Lesson tab | `mise run lesson:read` |
| 🛠 **Activity**: edit real files in `workspace/` | Activity tab + mission panel | your editor |
| 🔍 **Check**: static checks (files, YAML, `dbt parse`, the manifest) | **Run checks** | `mise run lesson:check` |
| 🚀 **Submit**: your work is copied, given a *freshly loaded* warehouse, built with dbt, and the data inspected | **Submit** | `mise run lesson:submit` |
| ★ **Complete**: recorded, next lesson unlocked; completed lessons stay open to revisit | | |

Checks explain **what** failed, **why**, and **what to do** (`→ …`). Submit never passes just
because you clicked it: every activity is validated against its actual learning objective
(the rows a query returns, dbt's manifest, relation types in `information_schema`, your
`run_results.json`, a container really running dbt).

## Curriculum

| Module | Status | You'll learn |
|---|---|---|
| **0 · Environment Setup** | ✅ 8 lessons | dbt & ELT, the modern data stack, `dbt init`, Core vs Cloud vs v2, pinning, mise, Docker + Compose, `profiles.yml`, `dbt debug`, first model |
| **1 · dbt Fundamentals** | ✅ 8 lessons | models & CTE style, sources, staging, refactoring + auditing, `ref()` & the DAG, `source()`, materialisations, node selection |
| 2 · YAML Configuration | planned | `dbt_project.yml`, properties, docs, columns, broken-YAML drill |
| 3 · Testing & Data Quality | planned | generic + custom tests, bad-data drill |
| 4 · Jinja & Reusability | planned | expressions, control flow, macros, `var()`, compilation |
| 5 · Seeds, Snapshots & Sources | planned | seeds, snapshots, freshness |
| 6 · Python in dbt | planned | Python models on dbt-duckdb, and adapter compatibility |
| 7 · Best Practices | planned | medallion layers, naming, incremental, docs, lineage, Git |

<details><summary>Module 0 and 1 lesson list</summary>

| # | Lesson | Activity (graded) |
|---|---|---|
| 0.1 | What is dbt? | Load the raw data; write a "before dbt" revenue query |
| 0.2 | The modern data stack | Profile raw data: find every dirty email |
| 0.3 | Understanding dbt projects | `dbt init`, then clean out the example code |
| 0.4 | dbt Core vs dbt Cloud | Pin dbt-core + dbt-duckdb (resolved with uv) |
| 0.5 | A local environment with mise | Project `mise.toml`: pins, venv, tasks (run for real) |
| 0.6 | Running dbt using Docker | Dockerfile + Compose (image built and run) |
| 0.7 | Connecting dbt to a local database | `profiles.yml`; `dbt debug` on host **and** in Docker |
| 0.8 | Your first dbt project | First model, `orders_per_day` |
| 1.1 | Understanding models | Promote the 0.1 query to a CTE-structured model |
| 1.2 | Sources and raw data | Declare the `shop` source (each table proven to resolve) |
| 1.3 | Staging models | `stg_customers` |
| 1.4 | Refactoring SQL into dbt models | `stg_orders`, `stg_payments`; marts onto `ref()`, **audited** |
| 1.5 | Understanding ref() | `customer_orders` mart; DAG and compiled-SQL checks |
| 1.6 | Understanding source() | Complete staging: one model per source table |
| 1.7 | Materialisations | Folder config + a `config()` override |
| 1.8 | Running dbt models | Graph selection, verified via your `run_results.json` |

</details>

The blueprint's Module 0 order was adjusted in one place: **"Understanding dbt projects"
(`dbt init`) comes before "Core vs Cloud"**, because `dbt init` refuses to initialise into
an existing directory, and lesson 0.4 writes `requirements.txt` into the new project.

## Why dbt Core v1 (and not v2)?

dbt Core 1.12 itself prints *"dbt v2 is available, and is the default for new
installations"*. The course deliberately pins **dbt-core 1.12.8 + dbt-duckdb 1.12.0**
because it runs fully locally with no account, and `dbt-duckdb` supports **Python models**
(Module 6), while dbt v2's built-in DuckDB adapter doesn't document Python-model support.
Lesson 0.4 teaches the Core / Cloud / v2 distinction explicitly. Project code (models, YAML,
Jinja, tests) transfers.

## Repo layout

```text
course/MM-module/
  module.yml              title, goal (planned modules list an outline)
  NN-lesson/
    lesson.md             the concept: objectives → concept → why → how → mistakes → takeaways → knowledge check
    activity.md           the hands-on task: objective, instructions, files, expected outcome, validation
    lesson.yml            title + the activity definition (id, files, commands, hints, completion, summary)
    checks.py             the grader: @check (static) / @submit (fresh warehouse)
    starter/              copied into workspace/ on start (never overwrites your files)
    solution/             reference solution, cumulative. Try not to peek. 🙈
datasets/                 ShopFlow raw CSVs (+ the seeded generator)
src/dbt_lessons/          the lab engine
  labkit.py               check framework + dbt/DuckDB helpers (t.dbt, t.manifest, t.model, t.query, …)
  runner.py               runs a lesson's checks: pretty terminal output or JSON events
  course.py               course discovery, progress, unlocking, knowledge-check parsing
  server.py, web/         the web UI (stdlib HTTP server, server-side Markdown, no build step)
  cli.py                  what the mise tasks call
  warehouse.py            the "EL" step: CSVs → raw schema in DuckDB
mise-tasks/               lab:*, lesson:*, dev:*
workspace/                YOUR work (git-ignored): shopflow/ (the dbt project), explore/, warehouse/
.lab-state/               your progress (progress.json) + grading scratch (git-ignored)
```

### How grading works

- **check** runs `@check` functions against your real `workspace/`. dbt writes to a scratch
  `--target-path`, so your own `target/` (and `run_results.json`) is never touched.
- **submit** runs the checks, then copies `workspace/` (minus `target/`, `.venv`, and
  `*.duckdb`) to `.lab-state/grading/`, loads a **fresh** warehouse, and runs the `@submit`
  functions: `dbt run`/`build`, then SQL assertions on the results. No "works on my machine".
- The first failure stops the run, and the rest are shown as skipped.

## Adding a lesson

1. Create `course/MM-module/NN-slug/` with `lesson.md`, `activity.md`, `lesson.yml`,
   `checks.py`, and optionally `starter/` and `solution/`. Paths inside them mirror `workspace/`.
2. Write checks against the **learning objective**, not just exit codes:

   ```python
   from dbt_lessons.labkit import check, submit

   @check("stg_orders depends only on its source")
   def _(t):
       t.expect_equal(t.depends_on("stg_orders"), {"source.shop.orders"}, "dependencies")

   @submit("every status is lowercase")
   def _(t):
       t.dbt("run", "--select", "stg_orders")
       bad = t.query("select count(*) from main.stg_orders where status <> lower(status)")[0][0]
       t.expect(bad == 0, f"{bad} statuses aren't lowercase.", fix="lower(status) as status")
   ```

3. If the solution needs commands run (e.g. a `dbt run` the checks look for), list them
   under `solution_commands:` in `lesson.yml`.
4. Prove it:

   ```bash
   mise run dev:test-solutions 1.3   # replays solutions 0..1.3 on a fresh workspace: must PASS
   mise run dev:test-starters 1.3    # solutions 0..1.2 + this starter: must FAIL
   mise run dev:test-solutions       # the whole course (~2 min)
   ```

A module with a `module.yml` but no lesson folders shows up as **planned** (outline only).

## Development

```bash
mise run dev:lint                    # ruff
LAB_UNLOCK_ALL=1 mise run lab        # browse every lesson without passing earlier ones
LAB_WORKSPACE=/tmp/ws LAB_STATE=/tmp/st mise run lab   # an isolated sandbox learner
python datasets/generate.py          # regenerate the (deterministic) dataset
```

## Troubleshooting

- **"Could not set lock on file" / IO errors** → DuckDB allows one writer. Quit any open
  `duckdb` shell (`mise run lab:sql`) before running dbt or `lab:load`.
- **`dbt: command not found`** → `mise install`, then `mise activate` for your shell, or use
  `mise exec -- dbt …`. From lesson 0.5 on, `workspace/shopflow` has its own `.venv`, so run
  `mise run deps` there.
- **"Config files … are not trusted"** → `mise trust` in that directory.
- **Docker checks fail** → start Docker Desktop / OrbStack / Colima. Lessons 0.6–0.7 need it.
- **Start over on a lesson** → `mise run lesson:reset` restores its starter files (yours are
  backed up to `workspace/.backup/`).
- **Graded wrong?** → `mise run dev:test-solutions <n>` runs the reference solution through
  the same grader.
