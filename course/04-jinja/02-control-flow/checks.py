import re

from dbt_lessons.labkit import check, submit

METHODS = ["card", "paypal", "gift_card", "bank_transfer"]
COLUMNS = ["order_id", *[f"{m}_amount" for m in METHODS], "total_amount", "main_payment_method"]


@check("order_payments loops over payment_methods instead of repeating itself")
def _(t):
    raw = t.model("order_payments")["raw_code"]
    t.expect(re.search(r"\{%-?\s*for\s+\w+\s+in\s+payment_methods", raw), "No {% for … in payment_methods %} loop.")
    t.expect(re.search(r"\{%-?\s*endfor", raw), "The loop has no {% endfor %}.")
    for m in METHODS[1:]:
        t.expect(
            f"'{m}'" not in raw.split("%}", 1)[-1],
            f"'{m}' is written out by hand below the {{% set %}}.",
            "Let the loop generate every method's column: the list should appear exactly once.",
        )


@check("main_payment_method uses an if inside a loop (loop.last) to build its list")
def _(t):
    raw = t.model("order_payments")["raw_code"]
    t.expect(re.search(r"\{%-?\s*if\b", raw), "No {% if %} in order_payments.")
    t.expect("loop.last" in raw or "loop.first" in raw, "Use loop.last (or loop.first) to place the commas.")


@check("the compiled SQL has one sum(case …) column per payment method")
def _(t):
    sql = t.compiled_sql("order_payments")
    t.expect("{%" not in sql and "{{" not in sql, "The compiled SQL still contains Jinja.")
    for m in METHODS:
        t.expect(f"as {m}_amount" in sql, f"No `{m}_amount` column in the compiled SQL.")


@check("order_payments is tested: order_id is the grain, main_payment_method is a known method")
def _(t):
    for kind in ("unique", "not_null"):
        t.expect(t.find_tests(kind, "order_payments", "order_id"), f"No {kind} test on order_payments.order_id.")
    av = t.find_tests("accepted_values", "order_payments", "main_payment_method")
    t.expect(av, "No accepted_values test on order_payments.main_payment_method.")
    t.expect_equal(sorted(av[0]["kwargs"].get("values") or []), sorted(METHODS), "accepted main payment methods")


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("order_payments has the right columns, one row per paid order, and correct sums")
def _(t):
    t.expect_equal(t.model_columns("order_payments"), COLUMNS, "columns of order_payments")
    want_rows = t.query("select count(distinct order_id) from raw.payments where status = 'success'")[0][0]
    t.expect_equal(t.query("select count(*) from main.order_payments")[0][0], want_rows, "rows")
    for m in METHODS:
        got = t.query(f"select sum({m}_amount) from main.order_payments")[0][0]
        want = t.query(
            f"select sum(amount_cents) / 100 from raw.payments where status = 'success' and payment_method = '{m}'"
        )[0][0]
        t.expect(abs(float(got) - float(want)) < 0.01, f"sum({m}_amount) is {got}, expected {want}.")
    off = t.query(
        "select count(*) from main.order_payments where abs(total_amount - ("
        + " + ".join(f"{m}_amount" for m in METHODS)
        + ")) > 0.001"
    )[0][0]
    t.expect_equal(off, 0, "orders whose method columns don't add up to total_amount")
