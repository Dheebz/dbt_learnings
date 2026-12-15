import json

from dbt_lessons.labkit import check, submit

WANT = {"model.shopflow.stg_customers", "model.shopflow.customer_orders"}


def short(ids) -> str:
    return ", ".join(sorted(i.split(".")[-1] for i in ids)) or "nothing"


@check("you've run dbt: workspace/shopflow/target/run_results.json exists")
def _(t):
    p = t.path("target/run_results.json", fix="Run: dbt run --select stg_customers+")
    t.data["rr"] = json.loads(p.read_text())


@check("your last run was a `dbt run` (or build) with a selection")
def _(t):
    args = t.data["rr"].get("args", {})
    t.expect(
        args.get("which") in {"run", "build"},
        f"The last command was `dbt {args.get('which')}`, not a run.",
        "Run: dbt run --select stg_customers+",
    )
    t.expect(
        args.get("select"),
        "The last run had no --select, so it rebuilt everything.",
        "Select just the changed model and its descendants.",
    )


@check("it built exactly stg_customers and everything downstream of it")
def _(t):
    ran = {r["unique_id"] for r in t.data["rr"]["results"] if r["unique_id"].startswith("model.")}
    missing, extra = WANT - ran, ran - WANT
    t.expect(
        not missing,
        f"Not rebuilt: {short(missing)} (ran: {short(ran)}).",
        "Downstream = descendants: put the + AFTER the name (stg_customers+).",
    )
    t.expect(
        not extra,
        f"Also rebuilt: {short(extra)}, which doesn't depend on stg_customers.",
        "+stg_customers would select parents; you want stg_customers+.",
    )


@check("every node in that run succeeded")
def _(t):
    bad = [(r["unique_id"], r["status"]) for r in t.data["rr"]["results"] if r["status"] != "success"]
    t.expect(not bad, f"Not successful: {bad}")


@submit("your run matches what dbt resolves stg_customers+ to")
def _(t):
    r = t.dbt("ls", "--select", "stg_customers+", "--resource-type", "model", "--output", "json", "--quiet")
    resolved = {json.loads(l)["unique_id"] for l in r.out.splitlines() if l.startswith("{")}
    t.expect_equal(resolved, WANT, "models selected by stg_customers+")


@submit("integration: dbt build of the whole project passes on a fresh warehouse")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out, "dbt build reported errors.")
