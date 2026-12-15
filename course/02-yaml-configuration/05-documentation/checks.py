import json
import re

from dbt_lessons.labkit import check, submit

MARTS = ["customer_orders", "orders_per_day", "revenue_by_status"]
DOC_USES = {
    "models/staging/_staging__models.yml": "stg_orders",
    "models/marts/_marts__models.yml": "revenue_by_status",
}


def docs(t) -> dict:
    return {d["name"]: d for d in t.manifest()["docs"].values() if d["package_name"] == "shopflow"}


@check("doc blocks: __overview__ and order_status are written (no TODOs left)")
def _(t):
    d = docs(t)
    for name in ("__overview__", "order_status"):
        t.expect(
            name in d,
            f"No doc block called {name}.",
            f"In a .md file under models/: {{% docs {name} %}} … {{% enddocs %}}",
        )
        body = d[name]["block_contents"]
        t.expect("TODO" not in body, f"The {name} doc block still contains a TODO.")
        t.expect(
            len(body.strip()) >= 80, f"The {name} doc block is too short to be useful ({len(body.strip())} chars)."
        )
    for status in ("placed", "shipped", "completed", "returned", "cancelled"):
        t.expect(status in d["order_status"]["block_contents"], f"order_status doesn't explain `{status}`.")


@check("the status column of stg_orders and revenue_by_status both reuse the order_status block")
def _(t):
    block = docs(t)["order_status"]["block_contents"].strip()
    for rel, model in DOC_USES.items():
        raw = t.read(rel)
        t.expect(
            re.search(r"""doc\(\s*['"]order_status['"]\s*\)""", raw),
            f'{rel} doesn\'t use {{{{ doc("order_status") }}}}.',
            "Reuse the block instead of copying its text: description: '{{ doc(\"order_status\") }}'",
        )
        col = t.model(model)["columns"].get("status")
        t.expect(col, f"{model} has no `status` column entry.", f"Add `columns: - name: status` under {model}.")
        t.expect_equal(col["description"].strip(), block, f"{model}.status description (rendered from the doc block)")


@check("customer_orders explains what lifetime_value means")
def _(t):
    desc = t.model("customer_orders")["description"]
    t.expect(
        "lifetime_value" in desc and len(desc) >= 80,
        "customer_orders' description should define lifetime_value (what's included, what isn't).",
        "Use a folded block (description: >) for a longer description.",
    )


@check("marts persist their docs to the warehouse (relation and columns)")
def _(t):
    for name in MARTS:
        pd = t.model(name)["config"].get("persist_docs") or {}
        t.expect(
            pd.get("relation") is True and pd.get("columns") is True,
            f"{name} resolves persist_docs = {pd}.",
            "Under marts: in dbt_project.yml → +persist_docs: {relation: true, columns: true}",
        )


@check("you generated the docs site: target/catalog.json covers every model")
def _(t):
    p = t.path("target/catalog.json", fix="Run: dbt docs generate")
    t.path("target/index.html", fix="Run: dbt docs generate")
    nodes = json.loads(p.read_text())["nodes"]
    missing = [n for n in t.models() if f"model.shopflow.{n}" not in nodes]
    t.expect(not missing, f"The catalog is missing {missing}.", "Run dbt build, then dbt docs generate.")


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("each mart's description is stored as a comment in the warehouse")
def _(t):
    for name in MARTS:
        want = " ".join(t.model(name)["description"].split())
        rows = t.query(
            f"select comment from duckdb_tables() where table_name = '{name}' "
            f"union all select comment from duckdb_views() where view_name = '{name}'"
        )
        got = " ".join((rows[0][0] or "").split()) if rows else ""
        t.expect(got == want, f"{name}'s warehouse comment is {got[:60]!r}, expected its description.")


@submit("revenue_by_status.status carries the order_status doc as a column comment")
def _(t):
    want = " ".join(docs(t)["order_status"]["block_contents"].split())
    rows = t.query(
        "select comment from duckdb_columns() where table_name = 'revenue_by_status' and column_name = 'status'"
    )
    got = " ".join((rows[0][0] or "").split()) if rows else ""
    t.expect_equal(got, want, "comment on revenue_by_status.status")


@submit("dbt docs generate succeeds")
def _(t):
    t.dbt("docs", "generate")
