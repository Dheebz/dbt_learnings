from dbt_lessons.labkit import check, submit

COLUMNS = [
    ("customer_id", "INTEGER"),
    ("number_of_orders", "BIGINT"),
    ("first_order_date", "DATE"),
    ("last_order_date", "DATE"),
    ("median_days_between_orders", "DOUBLE"),
]

EXPECTED = """
    with gaps as (
        select
            customer_id,
            order_id,
            order_date,
            date_diff('day', lag(order_date) over (
                partition by customer_id order by order_date, order_id
            ), order_date) as gap
        from main.stg_orders
    )
    select customer_id, count(*), min(order_date), max(order_date), median(gap)
    from gaps
    group by customer_id
    having count(*) >= 2
    order by customer_id
"""


@check("customer_order_cadence is a Python model built from stg_orders")
def _(t):
    node = t.model("customer_order_cadence")
    t.expect_equal(node["language"], "python", "customer_order_cadence's language")
    t.expect_equal(t.depends_on("customer_order_cadence"), {"model.stg_orders"}, "customer_order_cadence's parents")


@check("it's documented, with customer_id tested as its grain")
def _(t):
    t.expect(t.model("customer_order_cadence")["description"].strip(), "customer_order_cadence has no description.")
    for kind in ("unique", "not_null"):
        t.expect(
            t.find_tests(kind, model="customer_order_cadence", column="customer_id"),
            f"customer_order_cadence.customer_id has no {kind} test.",
        )


@submit("it builds, with dates as DATE (not TIMESTAMP)")
def _(t):
    t.dbt(
        "build",
        "--select",
        "+customer_order_cadence",
        "--indirect-selection",
        "cautious",
        what="building customer_order_cadence",
    )
    got = t.query(
        "select column_name, data_type from information_schema.columns "
        "where table_schema = 'main' and table_name = 'customer_order_cadence' order by ordinal_position"
    )
    t.expect_equal(
        got,
        COLUMNS,
        "customer_order_cadence's (column, type)",
        "pandas turns dates into datetime64, which DuckDB stores as TIMESTAMP: convert with .dt.date before returning.",
    )


@submit("every repeat customer, with the right median gap")
def _(t):
    got = t.query("select * from main.customer_order_cadence order by customer_id")
    want = t.query(EXPECTED)
    t.expect_equal(len(got), len(want), "number of repeat customers (two or more orders)")
    t.expect_equal(got, want, "(customer_id, number_of_orders, first, last, median gap)")
