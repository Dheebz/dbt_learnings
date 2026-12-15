import re
import shutil

from dbt_lessons import paths
from dbt_lessons.labkit import check, indent, submit

REQ = "requirements.txt"
LINE = re.compile(r"^([A-Za-z0-9_.\-\[\]]+)\s*(==|>=|<=|~=|>|<|!=)?\s*([^\s;#]*)")


def parse(text: str) -> dict[str, tuple[str, str]]:
    out = {}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line and (m := LINE.match(line)):
            out[m.group(1).lower().replace("_", "-")] = (m.group(2) or "", m.group(3))
    return out


@check("workspace/shopflow/requirements.txt exists")
def _(t):
    t.data["req"] = parse(t.read(REQ))
    t.expect(t.data["req"], "requirements.txt has no packages in it.")


@check("dbt-core is pinned exactly to the lab's version")
def _(t):
    req = t.data["req"]
    t.expect("dbt-core" in req, "dbt-core isn't listed.", "Add a line: dbt-core==<version>")
    op, ver = req["dbt-core"]
    t.expect(
        op == "==",
        f"dbt-core is pinned with '{op or 'nothing'}', not '=='.",
        "Use an exact pin so every machine installs the same version.",
    )
    t.expect_equal(ver, paths.DBT_CORE_VERSION, "dbt-core version", "Run `dbt --version` and copy Core's version.")


@check("the dbt-duckdb adapter is pinned exactly too")
def _(t):
    req = t.data["req"]
    t.expect("dbt-duckdb" in req, "No adapter! dbt-core alone can't connect to DuckDB.", "Add: dbt-duckdb==<version>")
    op, ver = req["dbt-duckdb"]
    t.expect(op == "==", f"dbt-duckdb is pinned with '{op or 'nothing'}', not '=='.")
    t.expect_equal(
        ver,
        paths.DBT_DUCKDB_VERSION,
        "dbt-duckdb version",
        "Run `dbt --version`: the version is listed under Plugins → duckdb.",
    )


@check("no dbt v2 or dbt Cloud packages")
def _(t):
    bad = [p for p in t.data["req"] if p == "dbt" or p.startswith("dbt-cloud")]
    t.expect(
        not bad,
        f"Remove {', '.join(bad)}: this course uses dbt Core v1 locally.",
        "`dbt` on PyPI is v2; you want `dbt-core` + `dbt-duckdb`.",
    )


@submit("the requirements resolve to dbt-core 1.12.8 + dbt-duckdb 1.12.0 on Python 3.13")
def _(t):
    uv = shutil.which("uv")
    t.expect(uv, "uv isn't on PATH, so the resolution can't be checked.", "Run: mise install")
    cmd = [uv, "pip", "compile", "--quiet", "--python-version", paths.PYTHON_VERSION, REQ]
    r = t.run(cmd)
    if not r.ok and ("network" in r.out.lower() or "connect" in r.out.lower()):
        r = t.run([*cmd[:3], "--offline", *cmd[3:]])  # no internet: resolve from uv's cache
    t.expect(
        r.ok,
        f"uv couldn't resolve your requirements:\n{indent(r.out)}",
        "Check the package names and versions for typos.",
    )
    got = parse(r.out)
    for pkg, ver in (("dbt-core", paths.DBT_CORE_VERSION), ("dbt-duckdb", paths.DBT_DUCKDB_VERSION)):
        t.expect_equal(got.get(pkg, ("", "missing"))[1], ver, f"{pkg} after resolution")
