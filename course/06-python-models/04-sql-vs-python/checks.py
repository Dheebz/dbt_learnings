from dbt_lessons.labkit import check, submit

EXPECTED = """
    select payment_method, count(*), sum(amount)
    from main.stg_payments
    where status = 'success'
    group by 1
    order by 1
"""


@check("payment_method_share is a SQL model now")
def _(t):
    t.expect(
        not t.exists("models/marts/payment_method_share.py"),
        "models/marts/payment_method_share.py is still there.",
        "Delete it once payment_method_share.sql replaces it: two files can't define the same model.",
    )
    node = t.model("payment_method_share")
    t.expect_equal(node["language"], "sql", "payment_method_share's language")
    t.expect_equal(t.depends_on("payment_method_share"), {"model.stg_payments"}, "payment_method_share's parents")


@check("it keeps the same columns")
def _(t):
    sql = t.model_sql("payment_method_share").lower()
    for column in ("payment_method", "number_of_payments", "total_amount", "share_of_revenue"):
        t.expect(column in sql, f"payment_method_share.sql doesn't produce {column}.")


@submit("it builds the same numbers, with money as DECIMAL")
def _(t):
    t.dbt(
        "build",
        "--select",
        "+payment_method_share",
        "--indirect-selection",
        "cautious",
        what="building payment_method_share",
    )
    types = dict(
        t.query(
            "select column_name, data_type from information_schema.columns "
            "where table_schema = 'main' and table_name = 'payment_method_share'"
        )
    )
    t.expect_equal(
        sorted(types), sorted(["payment_method", "number_of_payments", "total_amount", "share_of_revenue"]), "columns"
    )
    t.expect(
        types["total_amount"].startswith("DECIMAL"),
        f"total_amount is {types['total_amount']}, not DECIMAL: money has picked up floating point.",
        "sum() a DECIMAL column in SQL and it stays DECIMAL.",
    )
    got = t.query(
        "select payment_method, number_of_payments, total_amount, share_of_revenue"
        " from main.payment_method_share order by 1"
    )
    want = t.query(EXPECTED)
    t.expect_equal([r[:3] for r in got], want, "(payment_method, number_of_payments, total_amount)")
    t.expect(abs(sum(r[3] for r in got) - 1) < 1e-9, "share_of_revenue doesn't add up to 1.")
    total = sum(r[2] for r in want)
    for method, _, amount, share in got:
        t.expect(abs(float(share) - float(amount / total)) < 1e-9, f"share_of_revenue for {method} is wrong.")
