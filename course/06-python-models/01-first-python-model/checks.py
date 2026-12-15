import re

from dbt_lessons.labkit import check, submit

PANDAS = "3.1.2"


@check("requirements.txt pins pandas")
def _(t):
    req = t.read("requirements.txt")
    pins = re.findall(r"^\s*pandas\s*([=<>!~]=?)\s*([\w.]+)", req, re.M | re.I)
    t.expect(pins, "requirements.txt doesn't list pandas.", f"Add `pandas=={PANDAS}`, then run `mise run deps`.")
    t.expect_equal(pins[0], ("==", PANDAS), "the pandas pin (operator, version)", f"Pin it exactly: pandas=={PANDAS}")


@check("orders_by_weekday is a Python model built from stg_orders")
def _(t):
    node = t.model("orders_by_weekday")
    t.expect_equal(node["language"], "python", "orders_by_weekday's language", "Write it as orders_by_weekday.py.")
    t.expect_equal(t.depends_on("orders_by_weekday"), {"model.stg_orders"}, "orders_by_weekday's parents")


@submit("it builds a table with one row per weekday")
def _(t):
    t.dbt(
        "build", "--select", "+orders_by_weekday", "--indirect-selection", "cautious", what="building orders_by_weekday"
    )
    t.expect_equal(t.relation_type("main", "orders_by_weekday"), "BASE TABLE", "what orders_by_weekday is built as")
    t.expect_equal(
        t.model_columns("orders_by_weekday"),
        ["weekday_number", "weekday", "number_of_orders"],
        "orders_by_weekday's columns",
    )


@submit("the counts match the orders")
def _(t):
    got = t.query("select weekday_number, weekday, number_of_orders from main.orders_by_weekday order by 1")
    want = t.query(
        "select isodow(order_date), dayname(order_date), count(*) from main.stg_orders group by all order by 1"
    )
    t.expect_equal([(int(a), b, int(c)) for a, b, c in got], want, "(weekday_number, weekday, number_of_orders)")
