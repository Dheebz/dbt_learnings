import shutil

from dbt_lessons.labkit import check, indent, submit


@check("profiles.yml defines the shopflow profile with a default target")
def _(t):
    prof = t.yaml("profiles.yml")
    t.expect(
        isinstance(prof, dict) and "shopflow" in prof,
        f"No top-level `shopflow:` key (found: {', '.join(prof) if isinstance(prof, dict) else prof}).",
        "The profile name must match `profile: 'shopflow'` in dbt_project.yml.",
    )
    p = prof["shopflow"] or {}
    outputs = p.get("outputs") or {}
    t.expect(
        isinstance(outputs, dict) and outputs,
        "The shopflow profile has no `outputs:`.",
        "Indent `outputs:` under `shopflow:`, and `dev:` under `outputs:`.",
    )
    t.expect_equal(p.get("target"), "dev", "shopflow.target")
    t.expect("dev" in outputs, f"`target: dev` but there's no `dev` output (found: {', '.join(outputs)}).")
    t.data["dev"] = outputs["dev"] or {}


@check("the dev output uses duckdb, the warehouse file and 4 threads")
def _(t):
    dev = t.data["dev"]
    t.expect_equal(dev.get("type"), "duckdb", "outputs.dev.type")
    path = str(dev.get("path", ""))
    t.expect(
        not path.startswith(("/", "~")) and ":" not in path[:3],
        f"path is absolute ({path}). It'll break for teammates and in Docker.",
        "Use ../warehouse/shopflow.duckdb",
    )
    t.expect_equal(path, "../warehouse/shopflow.duckdb", "outputs.dev.path")
    t.expect_equal(dev.get("threads"), 4, "outputs.dev.threads")


@check("dbt debug passes")
def _(t):
    r = t.dbt("debug", expect_ok=False)
    t.expect(
        r.ok and "All checks passed" in r.out,
        f"dbt debug failed:\n{indent(r.out[-2000:])}",
        "Read the first [ERROR] line: it names the file and setting at fault.",
    )


@submit("dbt debug passes against a freshly loaded warehouse")
def _(t):
    r = t.dbt("debug", expect_ok=False)
    t.expect(r.ok and "Connection test: [OK connection ok]" in r.out, f"dbt debug failed:\n{indent(r.out[-2000:])}")


@submit("dbt can read raw.orders (it's connected to the REAL warehouse)")
def _(t):
    rows = t.dbt_show("select count(*) as orders from raw.orders")
    t.expect_equal(
        rows,
        [{"orders": 400}],
        "select count(*) from raw.orders, via dbt",
        "If the table doesn't exist, your path points at an empty new DuckDB file.",
    )


@submit("dbt debug passes inside your Docker container too")
def _(t):
    exe = shutil.which("docker")
    t.expect(exe, "docker isn't on PATH.")
    t.expect(
        t.run([exe, "info", "--format", "{{.ServerVersion}}"]).ok,
        "The Docker daemon isn't running.",
        "Start Docker, then submit again.",
    )
    r = t.run([exe, "compose", "run", "--rm", "-T", "dbt", "debug"], timeout=900)
    t.expect(
        r.ok and "All checks passed" in r.out,
        f"dbt debug in the container failed:\n{indent(r.out[-2500:])}",
        "Check the volume mounts in compose.yaml: the relative path must work inside the container too.",
    )
