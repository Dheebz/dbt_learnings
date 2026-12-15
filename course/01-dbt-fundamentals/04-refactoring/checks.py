from dbt_lessons.labkit import check, submit

OPD = "select order_date, count(*) from raw.orders group by 1 order by 1"
RBS = """select lower(o.status), count(distinct o.id), round(sum(p.amount_cents) / 100.0, 2)
from raw.orders o join raw.payments p on p.order_id = o.id where p.status = 'success' group by 1 order by 1"""


@check("no model hard-codes a raw.* table any more")
def _(t):
    offenders = [n for n, node in t.models().items() if "raw." in node["raw_code"].lower().replace('"', "")]
    t.expect(
        not offenders,
        f"Still hard-coding raw tables: {', '.join(sorted(offenders))}",
        "Use {{ source('shop', '…') }} in staging, and {{ ref('stg_…') }} everywhere else.",
    )


@check("files are in place: staging/stg_orders, staging/stg_payments, marts/orders_per_day, marts/revenue_by_status")
def _(t):
    want = {
        "stg_orders": "models/staging/stg_orders.sql",
        "stg_payments": "models/staging/stg_payments.sql",
        "orders_per_day": "models/marts/orders_per_day.sql",
        "revenue_by_status": "models/marts/revenue_by_status.sql",
    }
    for name, path in want.items():
        t.expect_equal(
            t.model(name)["original_file_path"],
            path,
            f"location of {name}",
            "Move/create the file at exactly that path (and delete the old copy).",
        )


@check("staging models depend only on their source")
def _(t):
    t.expect_equal(t.depends_on("stg_orders"), {"source.shop.orders"}, "stg_orders dependencies")
    t.expect_equal(t.depends_on("stg_payments"), {"source.shop.payments"}, "stg_payments dependencies")


@check("marts depend only on staging models, via ref()")
def _(t):
    t.expect_equal(
        t.depends_on("orders_per_day"),
        {"model.stg_orders"},
        "orders_per_day dependencies",
        "Import {{ ref('stg_orders') }}",
    )
    t.expect_equal(
        t.depends_on("revenue_by_status"),
        {"model.stg_orders", "model.stg_payments"},
        "revenue_by_status dependencies",
        "Import {{ ref('stg_orders') }} and {{ ref('stg_payments') }}",
    )


@submit("the whole project builds on a fresh warehouse")
def _(t):
    t.dbt("run")


@submit("stg_orders: the right columns, all statuses lowercase")
def _(t):
    t.expect_equal(t.model_columns("stg_orders"), ["order_id", "customer_id", "order_date", "status"], "columns")
    n, bad = t.query("select count(*), count(*) filter (where status <> lower(status)) from main.stg_orders")[0]
    t.expect_equal(n, 400, "row count")
    t.expect(bad == 0, f"{bad} statuses aren't lowercase.", "lower(status) as status")


@submit("stg_payments: the right columns, amount in dollars")
def _(t):
    t.expect_equal(
        t.model_columns("stg_payments"),
        ["payment_id", "order_id", "payment_method", "status", "amount", "created_at"],
        "columns",
    )
    got = t.query("select round(sum(amount), 2) from main.stg_payments")[0][0]
    want = t.query("select round(sum(amount_cents) / 100.0, 2) from raw.payments")[0][0]
    t.expect(
        abs(float(got) - float(want)) < 0.01,
        f"Total amount is {got}, expected {want} (dollars).",
        "amount_cents / 100.0 as amount (dollars, not cents)",
    )


@submit("audit: orders_per_day is unchanged by the refactor")
def _(t):
    t.expect_equal(t.model_columns("orders_per_day"), ["order_date", "number_of_orders"], "columns")
    got = t.query("select * from main.orders_per_day order by 1")
    t.expect(got == t.query(OPD), "orders_per_day's rows changed during the refactor.")


@submit("audit: revenue_by_status is unchanged by the refactor")
def _(t):
    t.expect_equal(t.model_columns("revenue_by_status"), ["status", "orders", "revenue"], "columns")
    got = t.query("select status, orders, round(revenue, 2) from main.revenue_by_status order by 1")
    want = t.query(RBS)
    t.expect(
        got == want,
        f"revenue_by_status changed.\nexpected: {want}\ngot:      {got}",
        "Only successful payments, count distinct order_id, sum the (dollar) amount.",
    )
