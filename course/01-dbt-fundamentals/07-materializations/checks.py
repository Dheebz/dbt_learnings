import re

from dbt_lessons.labkit import check, submit

EXPECTED = {
    "stg_customers": "view",
    "stg_orders": "view",
    "stg_payments": "view",
    "stg_products": "view",
    "stg_order_items": "view",
    "customer_orders": "table",
    "revenue_by_status": "table",
    "orders_per_day": "view",
}
DB_TYPE = {"view": "VIEW", "table": "BASE TABLE"}


@check("dbt_project.yml configures staging as views and marts as tables")
def _(t):
    cfg = (t.yaml("dbt_project.yml").get("models") or {}).get("shopflow") or {}
    for folder, mat in (("staging", "view"), ("marts", "table")):
        sub = cfg.get(folder)
        t.expect(
            isinstance(sub, dict),
            f"No `{folder}:` block under models: shopflow:",
            f"Add `{folder}:` indented under `shopflow:`.",
        )
        if "materialized" in sub:
            t.fail(
                f"`{folder}: materialized:` is missing the +, so dbt reads it as a folder name.",
                f"Write `+materialized: {mat}`.",
            )
        t.expect_equal(sub.get("+materialized"), mat, f"models.shopflow.{folder}.+materialized")


@check("orders_per_day overrides it with a config() block")
def _(t):
    raw = t.model("orders_per_day")["raw_code"]
    t.expect(
        re.search(r"\{\{\s*config\(\s*materialized\s*=\s*['\"]view['\"]\s*\)\s*\}\}", raw),
        "orders_per_day has no {{ config(materialized='view') }} block.",
    )


@check("dbt resolves the right materialisation for every model")
def _(t):
    models = t.models()
    for name, mat in EXPECTED.items():
        t.expect(name in models, f"Model {name} is missing.")
        got = models[name]["config"]["materialized"]
        t.expect(got == mat, f"{name} resolves to `{got}`, expected `{mat}`.")


@check("your warehouse has been rebuilt to match (you ran dbt run)")
def _(t):
    for name, mat in EXPECTED.items():
        got = t.relation_type("main", name)
        t.expect(
            got == DB_TYPE[mat],
            f"In your warehouse, {name} is {got or 'missing'}, expected {DB_TYPE[mat]}.",
            "Run `dbt run` to apply the new materialisations.",
        )


@submit("dbt run succeeds on a fresh warehouse")
def _(t):
    t.dbt("run")


@submit("every relation in the warehouse has the expected type")
def _(t):
    for name, mat in EXPECTED.items():
        t.expect_equal(t.relation_type("main", name), DB_TYPE[mat], f"information_schema type of {name}")
