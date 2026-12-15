import ast

from dbt_lessons.labkit import check, submit

FILE = "models/marts/product_return_rates.py"

EXPECTED = """
    select
        p.product_id,
        p.product_name,
        sum(i.quantity),
        sum(case when o.status = 'returned' then i.quantity else 0 end),
        sum(case when o.status = 'returned' then i.quantity else 0 end) / sum(i.quantity)
    from main.stg_order_items as i
    join main.stg_orders as o using (order_id)
    join main.stg_products as p using (product_id)
    group by all
    order by 1
"""


def code(t) -> str:
    return t.read(FILE)


def model_function(t) -> ast.FunctionDef:
    try:
        tree = ast.parse(code(t))
    except SyntaxError as e:
        t.fail(f"product_return_rates.py isn't valid Python: line {e.lineno}: {e.msg}")
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "model"]
    t.expect(fns, "product_return_rates.py has no `def model(dbt, session)` function.")
    return fns[0]


@check("1. no Jinja: Python models read parents with dbt.ref()")
def _(t):
    t.expect(
        "{{" not in code(t) and "{%" not in code(t),
        "product_return_rates.py has Jinja in it. dbt: `No jinja in python model code is allowed`.",
        'Read stg_products with dbt.ref("stg_products").df().',
    )


@check("2. model() returns the DataFrame")
def _(t):
    returns = [n for n in ast.walk(model_function(t)) if isinstance(n, ast.Return) and n.value is not None]
    t.expect(
        returns,
        "model() doesn't return anything. dbt: `model function should return only one dataframe object`.",
        "dbt writes whatever model() returns: return the result instead of printing it.",
    )


@check("3. every dbt.ref() has a literal model name")
def _(t):
    bad = [
        ast.unparse(n)
        for n in ast.walk(model_function(t))
        if isinstance(n, ast.Call)
        and ast.unparse(n.func) in {"dbt.ref", "dbt.source", "dbt.config", "dbt.config.get"}
        and not all(isinstance(a, ast.Constant) for a in n.args)
    ]
    t.expect(
        not bad,
        f"Not a literal: {', '.join(bad)}. dbt reads these calls from the code when it parses, without running "
        "it, so it can't know what a variable holds.",
        'Write one call per parent: items = dbt.ref("stg_order_items").df(), and so on.',
    )


@check("4. it's materialised as something Python models can be")
def _(t):
    materialized = t.model("product_return_rates")["config"]["materialized"]
    t.expect(
        materialized in {"table", "incremental"},
        f'It\'s materialised as {materialized}. dbt: `Materialization "materialization_{materialized}_duckdb" only '
        "supports languages ['sql']`.",
        "Python models can only be tables or incremental.",
    )
    t.expect_equal(
        t.depends_on("product_return_rates"),
        {"model.stg_order_items", "model.stg_orders", "model.stg_products"},
        "product_return_rates' parents",
    )


@submit("it builds, and the return rates are right")
def _(t):
    t.dbt(
        "build",
        "--select",
        "+product_return_rates",
        "--indirect-selection",
        "cautious",
        what="building product_return_rates",
    )
    got = t.query(
        "select product_id, product_name, units_sold, units_returned, return_rate"
        " from main.product_return_rates order by 1"
    )
    want = t.query(EXPECTED)
    t.expect_equal(len(got), len(want), "number of products that have sold")
    for g, w in zip(got, want, strict=True):
        t.expect_equal(
            (g[0], g[1], int(g[2]), int(g[3]), round(g[4], 9)),
            (w[0], w[1], int(w[2]), int(w[3]), round(w[4], 9)),
            "(product_id, name, units_sold, units_returned, return_rate)",
        )
