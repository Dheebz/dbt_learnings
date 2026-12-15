import re

from dbt_lessons.labkit import check, submit

EXPECTED = """
    select o.order_id, o.customer_id, c.email, o.order_date
    from main.stg_orders as o
    join main.stg_customers as c using (customer_id)
    where o.status = 'returned'
    order by 1
"""

PREFIX = {"staging": "stg_", "intermediate": "int_"}


def layer(node: dict) -> str:
    parts = node["original_file_path"].split("/")
    return parts[1] if len(parts) > 2 else "(models root)"


def audit(t) -> dict[str, list[str]]:
    """Every convention, and the models that break it."""
    found: dict[str, list[str]] = {
        "names are lowercase snake_case": [],
        "every model is in staging, intermediate or marts": [],
        "staging models are stg_*, intermediate int_*, and nothing else uses those prefixes": [],
        "a staging model reads exactly one source, and nothing else": [],
        "only staging models read sources": [],
        "every model has a description": [],
    }
    for name, node in sorted(t.models().items()):
        where = layer(node)
        parents = node["depends_on"]["nodes"]
        sources = [p for p in parents if p.startswith("source.")]
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            found["names are lowercase snake_case"].append(name)
        if where not in {"staging", "intermediate", "marts"}:
            found["every model is in staging, intermediate or marts"].append(f"{name} ({where})")
        wanted = PREFIX.get(where)
        if (wanted and not name.startswith(wanted)) or (not wanted and name.startswith(tuple(PREFIX.values()))):
            found["staging models are stg_*, intermediate int_*, and nothing else uses those prefixes"].append(
                f"{name} ({where})"
            )
        if where == "staging" and (len(sources) != 1 or len(parents) != 1):
            found["a staging model reads exactly one source, and nothing else"].append(name)
        if where != "staging" and sources:
            found["only staging models read sources"].append(f"{name} ({where})")
        if not node["description"].strip():
            found["every model has a description"].append(name)
    return found


def expect_rule(t, rule: str, fix: str) -> None:
    broken = audit(t)[rule]
    t.expect(not broken, f"Broken by: {', '.join(broken)}", fix)


@check("staging is only stg_ models, each reading one source")
def _(t):
    expect_rule(
        t,
        "staging models are stg_*, intermediate int_*, and nothing else uses those prefixes",
        "returned_orders isn't staging: it's a mart for the returns team. Move it to models/marts/.",
    )
    expect_rule(t, "a staging model reads exactly one source, and nothing else", "")


@check("only staging models read sources")
def _(t):
    expect_rule(
        t,
        "only staging models read sources",
        "Build returned_orders from ref('int_orders') and ref('stg_customers'): they already clean the raw data.",
    )


@check("names and folders follow the conventions")
def _(t):
    expect_rule(t, "names are lowercase snake_case", "")
    expect_rule(t, "every model is in staging, intermediate or marts", "")


@check("every model has a description")
def _(t):
    expect_rule(
        t,
        "every model has a description",
        "Describe each one in its folder's properties file, e.g. models/marts/_marts__models.yml.",
    )


@check("returned_orders' grain is tested")
def _(t):
    for kind in ("unique", "not_null"):
        t.expect(
            t.find_tests(kind, model="returned_orders", column="order_id"),
            f"returned_orders.order_id has no {kind} test.",
        )


@submit("the project builds, and returned_orders has clean emails")
def _(t):
    t.dbt("build", what="dbt build")
    got = t.query("select order_id, customer_id, email, order_date from main.returned_orders order by 1")
    t.expect_equal(got, t.query(EXPECTED), "returned_orders (order_id, customer_id, email, order_date)")
