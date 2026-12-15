import re

from dbt_lessons.labkit import check, submit

METHODS = ["card", "paypal", "gift_card", "bank_transfer"]
VAR = re.compile(r"var\(\s*['\"](\w+)['\"]")


@check("dbt_project.yml declares the two project variables")
def _(t):
    v = t.yaml("dbt_project.yml").get("vars")
    t.expect(isinstance(v, dict), "No `vars:` mapping at the top level of dbt_project.yml.")
    t.expect_equal(v.get("payment_methods"), METHODS, "vars.payment_methods")
    t.expect_equal(v.get("excluded_order_statuses"), ["cancelled"], "vars.excluded_order_statuses")


@check("order_payments and product_sales read the variables, not hard-coded lists")
def _(t):
    op = t.model_sql("order_payments")
    t.expect("payment_methods" in VAR.findall(op), "order_payments doesn't call var('payment_methods').")
    t.expect("'paypal'" not in op, "order_payments still lists the payment methods itself.")
    ps = t.model_sql("product_sales")
    t.expect("excluded_order_statuses" in VAR.findall(ps), "product_sales doesn't call var('excluded_order_statuses').")
    t.expect("'cancelled'" not in ps, "product_sales still hard-codes 'cancelled'.")


@check("--vars really changes the compiled SQL")
def _(t):
    t.dbt(
        "compile",
        "--select",
        "order_payments",
        "product_sales",
        "--quiet",
        "--vars",
        "{payment_methods: [card, paypal], excluded_order_statuses: [cancelled, returned]}",
    )
    base = t.scratch / "target" / "compiled" / "shopflow" / "models" / "marts"
    op = (base / "order_payments.sql").read_text()
    t.expect("card_amount" in op and "paypal_amount" in op, "With two methods, order_payments lost card/paypal.")
    t.expect("gift_card_amount" not in op, "With payment_methods: [card, paypal], gift_card_amount is still there.")
    ps = (base / "product_sales.sql").read_text()
    t.expect(
        re.search(r"not\s+in\s*\(\s*'cancelled'\s*,\s*'returned'\s*\)", ps),
        "With two excluded statuses, product_sales should compile to: not in ('cancelled', 'returned').",
        "Quote every status and put commas between them (loop.last, or the join filter).",
    )


@submit("the project builds on a fresh warehouse, with the default variables")
def _(t):
    t.dbt("build")
    got = t.query("select sum(units_sold) from main.product_sales")[0][0]
    want = t.query(
        "select sum(i.quantity) from raw.order_items i join raw.orders o on o.id = i.order_id "
        "where lower(o.status) <> 'cancelled'"
    )[0][0]
    t.expect_equal(got, want, "units sold with the default excluded statuses")


@submit("overriding excluded_order_statuses on the command line changes the numbers")
def _(t):
    t.dbt("run", "--select", "product_sales", "--vars", "{excluded_order_statuses: [cancelled, returned]}")
    got = t.query("select sum(units_sold) from main.product_sales")[0][0]
    want = t.query(
        "select sum(i.quantity) from raw.order_items i join raw.orders o on o.id = i.order_id "
        "where lower(o.status) not in ('cancelled', 'returned')"
    )[0][0]
    t.expect_equal(got, want, "units sold excluding cancelled AND returned orders")
