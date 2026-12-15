import json

from dbt_lessons.labkit import check, submit

WANTED = {
    "revenue_dashboard": ("dashboard", {"revenue_by_status", "revenue_by_country", "payment_method_share"}),
    "reminder_emails": ("application", {"customer_segments", "customer_order_cadence"}),
}


def exposures(t) -> dict[str, dict]:
    return {e["name"]: e for e in t.manifest()["exposures"].values()}


@check("both exposures exist, with the right type and dependencies")
def _(t):
    found = exposures(t)
    for name, (kind, models) in WANTED.items():
        t.expect(
            name in found, f"dbt doesn't see an exposure called {name}.", "Add it under exposures: in a .yml file."
        )
        e = found[name]
        t.expect_equal(e["type"], kind, f"{name}'s type")
        t.expect_equal({n.split(".")[-1] for n in e["depends_on"]["nodes"]}, models, f"the models {name} depends on")


@check("each exposure says who owns it and how mature it is")
def _(t):
    for name in WANTED:
        e = exposures(t)[name]
        t.expect((e.get("description") or "").strip(), f"{name} has no description.")
        t.expect((e.get("owner") or {}).get("email"), f"{name} has no owner email: who do you tell when it breaks?")
        t.expect(e.get("maturity") in {"low", "medium", "high"}, f"{name} has no maturity (low, medium or high).")


@submit("dbt build --select +exposure:revenue_dashboard builds exactly what the dashboard needs")
def _(t):
    t.dbt(
        "build", "--select", "+exposure:revenue_dashboard", "--indirect-selection", "cautious", what="building upstream"
    )
    results = json.loads((t.scratch / "target" / "run_results.json").read_text())["results"]
    built = {r["unique_id"].split(".")[-1] for r in results if r["unique_id"].startswith("model.")}
    for model in ("revenue_by_status", "int_orders", "stg_payments", "customer_orders"):
        t.expect(model in built, f"{model} wasn't built, but the dashboard depends on it.")
    for model in ("product_sales", "customer_segments"):
        t.expect(model not in built, f"{model} was built, but the dashboard doesn't use it.")


@submit("dbt docs generate documents every model")
def _(t):
    t.dbt("build", "--indirect-selection", "cautious", what="dbt build")
    t.dbt("docs", "generate", what="dbt docs generate")
    catalog = json.loads((t.scratch / "target" / "catalog.json").read_text())
    in_catalog = {n.split(".")[-1] for n in catalog["nodes"] if n.startswith("model.")}
    models = {name for name, node in t.models().items() if node["config"]["materialized"] != "ephemeral"}
    missing = sorted(models - in_catalog)
    t.expect(not missing, f"Not in the catalog: {', '.join(missing)}.")
