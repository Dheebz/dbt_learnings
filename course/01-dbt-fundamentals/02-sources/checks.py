from dbt_lessons.labkit import check, submit

TABLES = ["customers", "orders", "order_items", "products", "payments"]


@check("dbt parses the project and finds a source called shop")
def _(t):
    names = {s["source_name"] for s in t.sources().values()}
    t.expect(
        "shop" in names,
        f"No source named `shop` (found: {', '.join(sorted(names)) or 'none'}).",
        "Declare it in models/staging/_sources.yml under `sources:`.",
    )


@check("all five raw tables are declared")
def _(t):
    declared = {s["name"] for s in t.sources().values() if s["source_name"] == "shop"}
    missing = [x for x in TABLES if x not in declared]
    extra = sorted(declared - set(TABLES))
    t.expect(not missing, f"Missing from source shop: {', '.join(missing)}")
    t.expect(not extra, f"Unexpected tables (typo?): {', '.join(extra)}", f"The raw tables are: {', '.join(TABLES)}")


@check("the source points at the raw schema")
def _(t):
    wrong = {
        s["name"]: s["schema"] for s in t.sources().values() if s["source_name"] == "shop" and s["schema"] != "raw"
    }
    t.expect(
        not wrong,
        f"These tables would be looked up in the wrong schema: {wrong}",
        "Add `schema: raw` to the shop source (without it, dbt assumes schema `shop`).",
    )


@check("the source and every table have a description")
def _(t):
    shop = [s for s in t.sources().values() if s["source_name"] == "shop"]
    t.expect(shop[0]["source_description"].strip(), "The shop source has no description.")
    undocumented = [s["name"] for s in shop if not s["description"].strip()]
    t.expect(not undocumented, f"No description on: {', '.join(undocumented)}")
    t.expect_equal(shop[0].get("loader"), "lab:load", "loader")


@submit("every declared source resolves to a real table on a fresh warehouse")
def _(t):
    for name in TABLES:
        rows = t.dbt_show(f"select count(*) as n from {{{{ source('shop', '{name}') }}}}")
        t.expect(rows and rows[0]["n"] > 0, f"source('shop', '{name}') is empty.")
