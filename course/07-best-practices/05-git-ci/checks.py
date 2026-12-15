import shutil

from dbt_lessons.labkit import check, submit

IGNORED = ["target/", "logs/", "dbt_packages/", ".venv/", "last_run/", "prod_artifacts/"]
TRACKED = ["dbt_project.yml", "selectors.yml", "models/marts/customer_orders.sql", "requirements.txt"]


def git(t, *args: str):
    return t.run(["git", *args], cwd=t.project)


def ls(t, *args: str) -> list[str]:
    r = t.dbt("ls", *args, "--resource-type", "model", "--output", "name", "--quiet", what="dbt ls")
    return sorted(line.strip() for line in r.out.splitlines() if line.strip())


@check("shopflow is its own Git repository, with at least one commit")
def _(t):
    top = git(t, "rev-parse", "--show-toplevel")
    t.expect(
        top.ok and top.out.strip() == str(t.project.resolve()),
        "workspace/shopflow isn't a Git repository of its own.",
        "cd shopflow && git init -b main",
    )
    t.expect(git(t, "rev-parse", "HEAD").ok, "The repository has no commits yet.", 'git add -A && git commit -m "..."')


@check(".gitignore keeps build output, environments and saved state out of Git")
def _(t):
    t.path(".gitignore")
    missing = [p for p in IGNORED if not git(t, "check-ignore", "-q", "--no-index", p + "x").ok]
    t.expect(not missing, f".gitignore doesn't ignore: {', '.join(missing)}")


@check("the project is committed, and nothing generated is")
def _(t):
    files = git(t, "ls-files").out.split()
    untracked = [f for f in TRACKED if f not in files]
    t.expect(not untracked, f"Not committed: {', '.join(untracked)}.", "git add -A && git commit")
    generated = [f for f in files if f.startswith(tuple(IGNORED)) or f.endswith((".duckdb", ".wal"))]
    t.expect(
        not generated,
        f"Committed by mistake: {', '.join(generated[:5])}{' ...' if len(generated) > 5 else ''}",
        "git rm -r --cached <path>, then commit. .gitignore only affects files that aren't tracked yet.",
    )


@check("selectors.yml has a ci selector: what changed, and everything downstream")
def _(t):
    found = {s.get("name"): s for s in (t.yaml("selectors.yml") or {}).get("selectors") or []}
    t.expect("ci" in found, "selectors.yml has no selector called ci.")
    t.expect((found["ci"].get("description") or "").strip(), "The ci selector has no description.")
    d = found["ci"].get("definition") or {}
    t.expect_equal((d.get("method"), d.get("value"), d.get("children")), ("state", "modified", True), "ci's definition")


@submit("with production's manifest, an unchanged project selects nothing")
def _(t):
    t.dbt("parse", what="dbt parse")
    state = t.scratch / "prod_artifacts"
    state.mkdir(exist_ok=True)
    shutil.copy(t.scratch / "target" / "manifest.json", state / "manifest.json")
    t.data["state"] = str(state)
    t.expect_equal(ls(t, "--selector", "ci", "--state", str(state)), [], "models the ci selector picks")


@submit("change stg_products, and ci selects it and everything downstream")
def _(t):
    path = t.path("models/staging/stg_products.sql")
    path.write_text(path.read_text() + "\n-- a change under review\n")
    got = ls(t, "--selector", "ci", "--state", t.data["state"])
    t.expect_equal(got, ls(t, "--select", "stg_products+"), "models the ci selector picks")
