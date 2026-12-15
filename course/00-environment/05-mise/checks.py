import json
import os
import shutil

from dbt_lessons import paths
from dbt_lessons.labkit import check, indent, submit


def task_cmd(tasks: dict, name: str) -> str:
    task = tasks.get(name)
    if isinstance(task, str):
        return task
    if isinstance(task, dict):
        run = task.get("run", "")
        return " && ".join(run) if isinstance(run, list) else str(run)
    return ""


@check("workspace/shopflow/mise.toml is valid TOML")
def _(t):
    t.data["cfg"] = t.toml("mise.toml")


@check("[tools] pins python 3.13 and uv")
def _(t):
    tools = t.data["cfg"].get("tools") or {}
    py = str(tools.get("python", ""))
    t.expect(py, "[tools] doesn't pin python.", 'Add: python = "3.13"')
    t.expect(
        py.startswith(paths.PYTHON_VERSION),
        f'python is pinned to "{py}", but dbt-core 1.12 + this course use 3.13.',
        'Use python = "3.13"',
    )
    t.expect("uv" in tools, "[tools] doesn't pin uv (your deps task needs it).", 'Add: uv = "0.13.15"')
    t.expect(str(tools["uv"]) != "latest", 'uv = "latest" isn\'t a pin.', 'Use an exact version, e.g. "0.13.15".')


@check("[env] creates and activates a .venv")
def _(t):
    env = t.data["cfg"].get("env") or {}
    venv = ((env.get("_") or {}).get("python") or {}).get("venv")
    t.expect(venv, "No `_.python.venv` under [env].", '_.python.venv = { path = ".venv", create = true }')
    if isinstance(venv, dict):
        t.expect_equal(venv.get("path"), ".venv", "_.python.venv path")
        t.expect(venv.get("create") is True, "The venv won't be created automatically.", "Add create = true")
    else:
        t.expect_equal(venv, ".venv", "_.python.venv path")


@check("tasks: deps installs requirements.txt, debug and build run dbt")
def _(t):
    tasks = t.data["cfg"].get("tasks") or {}
    deps = task_cmd(tasks, "deps")
    t.expect(deps, "No [tasks.deps].", 'Add [tasks.deps] with run = "uv pip install -r requirements.txt"')
    t.expect(
        "requirements.txt" in deps and "install" in deps,
        f"The deps task should install requirements.txt, but it runs: {deps!r}",
    )
    t.expect("dbt debug" in task_cmd(tasks, "debug"), "[tasks.debug] should run `dbt debug`.")
    t.expect("dbt build" in task_cmd(tasks, "build"), "[tasks.build] should run `dbt build`.")


@check(".venv/ is git-ignored")
def _(t):
    ignored = t.read(".gitignore").split()
    t.expect(
        ".venv/" in ignored or ".venv" in ignored,
        ".gitignore doesn't ignore .venv/",
        "Add a line `.venv/` to workspace/shopflow/.gitignore",
    )


def mise(t, *args, timeout=300):
    exe = shutil.which("mise")
    t.expect(exe, "mise isn't on PATH.", "Install mise: https://mise.jdx.dev")
    env = {
        "MISE_TRUSTED_CONFIG_PATHS": str(t.project),
        "MISE_YES": "1",
        "VIRTUAL_ENV": "",
        "PATH": os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if "/.venv/" not in p),
    }
    return t.run([exe, *args], env=env, timeout=timeout)


@submit("mise loads your config and lists the deps, debug and build tasks")
def _(t):
    r = mise(t, "tasks", "ls", "--json")
    t.expect(r.ok, f"mise couldn't load your config:\n{indent(r.out)}")
    names = {task["name"] for task in json.loads(r.out[r.out.index("[") :])}
    missing = {"deps", "debug", "build"} - names
    t.expect(not missing, f"mise doesn't see these tasks: {', '.join(sorted(missing))}")


@submit("inside the project, python is 3.13 from the project's .venv")
def _(t):
    r = mise(t, "exec", "--", "python", "-c", "import sys; print('PYINFO', sys.version.split()[0], sys.prefix)")
    t.expect(r.ok, f"mise exec -- python failed:\n{indent(r.out)}", "Run `mise install` and check [tools].")
    info = [l.split(maxsplit=2) for l in r.out.splitlines() if l.startswith("PYINFO ")]
    t.expect(info, f"Couldn't read python's version:\n{indent(r.out)}")
    _, version, prefix = info[-1]
    t.expect(version.startswith(paths.PYTHON_VERSION + "."), f"python is {version}, expected 3.13.x")
    t.expect(
        prefix.endswith("shopflow/.venv"),
        f"python isn't running from the project venv (prefix: {prefix})",
        'Check `_.python.venv = { path = ".venv", create = true }`.',
    )


@submit("`mise run deps` installs dbt Core 1.12.8 into the project venv")
def _(t):
    r = mise(t, "run", "deps")
    t.expect(r.ok, f"`mise run deps` failed:\n{indent(r.out[-2000:])}")
    dbt = t.project / ".venv" / "bin" / "dbt"
    t.expect(
        dbt.exists(),
        "After `mise run deps` there's no .venv/bin/dbt.",
        "The deps task must install requirements.txt into the venv mise activates.",
    )
    v = t.run([str(dbt), "--version"])
    t.expect(
        f"installed: {paths.DBT_CORE_VERSION}" in v.out,
        f"The venv's dbt isn't Core {paths.DBT_CORE_VERSION}:\n{indent(v.out)}",
    )
