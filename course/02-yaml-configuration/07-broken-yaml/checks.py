import re

from dbt_lessons.labkit import Fail, check, submit

YML = "models/marts/_product_sales.yml"
COLUMNS = ["product_id", "product_name", "category", "units_sold", "number_of_orders", "gross_revenue"]


@check("_product_sales.yml has no tabs and is valid YAML")
def _(t):
    text = t.read(YML)
    tabs = [i for i, line in enumerate(text.splitlines(), start=1) if "\t" in line]
    t.expect(
        not tabs,
        f"Line {tabs[0] if tabs else '?'} of {YML} contains a tab character. YAML allows only spaces.",
        "Replace the tab with spaces, lined up with its siblings. (dbt reports this as "
        "'found character that cannot start any token'.)",
    )
    t.yaml(YML)


@check("dbt accepts the structure of the file")
def _(t):
    try:
        t.manifest()
    except Fail as e:
        if "is not of type 'array'" in e.msg:
            t.fail(
                "dbt parsed the YAML but rejected its shape: `columns` must be a LIST.",
                "Each column is a list item:  - name: product_id  (then description: lined up under name).",
            )
        raise


@check("the properties match a real model (no 'Did not find matching node')")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    ghosts = [ln.split("]: ")[-1] for ln in r.out.splitlines() if "Did not find matching node" in ln]
    t.expect(not ghosts, "\n".join(ghosts), "`name:` must be the model's file name: product_sales.")


@check("product_sales is described by the product_sales doc block")
def _(t):
    t.expect(
        re.search(r"""doc\(\s*['"]product_sales['"]\s*\)""", t.read(YML)),
        "The model description no longer uses the product_sales doc block.",
        "Keep it, quoted: description: '{{ doc(\"product_sales\") }}'",
    )
    block = next(d["block_contents"] for d in t.manifest()["docs"].values() if d["name"] == "product_sales").strip()
    t.expect_equal(t.model("product_sales")["description"].strip(), block, "product_sales description")


@check("every column of product_sales is documented, as a list entry")
def _(t):
    cols = t.model("product_sales")["columns"]
    ghosts = sorted(set(cols) - set(COLUMNS))
    t.expect(not ghosts, f"Documented columns that product_sales doesn't have: {ghosts}")
    missing = [c for c in COLUMNS if not (cols.get(c, {}).get("description") or "").strip()]
    t.expect(not missing, f"Undocumented: {', '.join(missing)}")
    gross = cols["gross_revenue"]["description"]
    t.expect(
        gross.startswith("Revenue:"), f"gross_revenue's description was changed: {gross!r}", "Keep the text, quote it."
    )


@check("product_sales is configured as a table, tagged finance")
def _(t):
    m = t.model("product_sales")
    t.expect_equal(m["config"]["materialized"], "table", "product_sales materialized")
    t.expect(
        "finance" in m["tags"],
        f"product_sales has tags {m['tags']}: the finance tag was silently ignored.",
        "A top-level `tags:` on a model does nothing. Move it under `config:`.",
    )


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("product_sales is a real table with one row per product, and the numbers add up")
def _(t):
    t.expect_equal(t.relation_type("main", "product_sales"), "BASE TABLE", "relation type of product_sales")
    t.expect_equal(t.query("select count(*) from main.product_sales")[0][0], 20, "rows (one per product)")
    got = t.query("select sum(units_sold) from main.product_sales")[0][0]
    want = t.query(
        "select sum(i.quantity) from raw.order_items i join raw.orders o on o.id = i.order_id "
        "where lower(o.status) <> 'cancelled'"
    )[0][0]
    t.expect_equal(got, want, "total units sold (cancelled orders excluded)")
