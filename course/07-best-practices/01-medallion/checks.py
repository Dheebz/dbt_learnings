from dbt_lessons.labkit import check, submit

# The marts' numbers before the refactor, computed straight from staging.
CUSTOMERS = """
    select
        c.customer_id,
        count(o.order_id),
        cast(coalesce(sum(p.paid), 0) as decimal(12, 2))
    from main.stg_customers as c
    left join main.stg_orders as o on o.customer_id = c.customer_id
    left join (
        select order_id, sum(amount) as paid from main.stg_payments where status = 'success' group by 1
    ) as p on p.order_id = o.order_id
    group by 1
    order by 1
"""

REVENUE = """
    select o.status, count(distinct o.order_id), sum(p.amount)
    from main.stg_orders as o
    join main.stg_payments as p on p.order_id = o.order_id and p.status = 'success'
    group by 1
    order by 1
"""


def layer(node: dict) -> str:
    parts = node["original_file_path"].split("/")
    return parts[1] if len(parts) > 2 else "(models root)"


@check("int_orders lives in models/intermediate and is configured as a building block")
def _(t):
    node = t.model("int_orders")
    t.expect_equal(node["original_file_path"], "models/intermediate/int_orders.sql", "int_orders' file")
    t.expect(
        node["config"]["materialized"] in {"view", "ephemeral"},
        f"int_orders is materialised as {node['config']['materialized']}.",
        "Configure the whole folder in dbt_project.yml: intermediate: {+materialized: view}.",
    )
    t.expect(
        "intermediate" in node["config"]["tags"],
        "int_orders isn't tagged intermediate.",
        'Tag the folder in dbt_project.yml: +tags: ["intermediate"].',
    )


@check("int_orders is built from stg_orders and stg_payments, documented and tested")
def _(t):
    t.expect_equal(t.depends_on("int_orders"), {"model.stg_orders", "model.stg_payments"}, "int_orders' parents")
    node = t.model("int_orders")
    t.expect(node["description"].strip(), "int_orders has no description.")
    t.expect(
        (node.get("patch_path") or "").endswith("models/intermediate/_intermediate__models.yml"),
        "int_orders isn't described in models/intermediate/_intermediate__models.yml.",
    )
    for kind in ("unique", "not_null"):
        t.expect(t.find_tests(kind, model="int_orders", column="order_id"), f"int_orders.order_id has no {kind} test.")


@check("customer_orders and revenue_by_status read int_orders, not payments")
def _(t):
    t.expect_equal(
        t.depends_on("customer_orders"), {"model.stg_customers", "model.int_orders"}, "customer_orders' parents"
    )
    t.expect_equal(t.depends_on("revenue_by_status"), {"model.int_orders"}, "revenue_by_status' parents")


@check("every layer reads only from the layer before it")
def _(t):
    problems = []
    for name, node in sorted(t.models().items()):
        where = layer(node)
        parents = node["depends_on"]["nodes"]
        sources = [p for p in parents if p.startswith("source.")]
        refs = [p.split(".")[-1] for p in parents if p.startswith("model.")]
        if where == "staging" and refs:
            problems.append(f"{name} (staging) refs {', '.join(refs)}: staging reads sources only")
        if where != "staging" and sources:
            problems.append(f"{name} ({where}) reads a source directly: only staging models do")
        if where == "intermediate":
            marts = [r for r in refs if layer(t.model(r)) == "marts"]
            if marts:
                problems.append(f"{name} (intermediate) refs the mart {', '.join(marts)}")
    t.expect(not problems, "Layer rules broken:\n  " + "\n  ".join(problems))


@submit("the whole project builds and passes its tests")
def _(t):
    t.dbt("build", what="dbt build")


@submit("the refactored marts give the same numbers as before")
def _(t):
    got = t.query("select customer_id, number_of_orders, lifetime_value from main.customer_orders order by 1")
    t.expect_equal(got, t.query(CUSTOMERS), "customer_orders (customer_id, number_of_orders, lifetime_value)")
    got = t.query("select status, orders, revenue from main.revenue_by_status order by 1")
    t.expect_equal(got, t.query(REVENUE), "revenue_by_status (status, orders, revenue)")
