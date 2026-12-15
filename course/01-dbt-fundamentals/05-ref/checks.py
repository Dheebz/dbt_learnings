from dbt_lessons.labkit import check, submit

MODEL = "customer_orders"
COLUMNS = [
    "customer_id",
    "first_name",
    "last_name",
    "email",
    "first_order_date",
    "most_recent_order_date",
    "number_of_orders",
    "lifetime_value",
]
EXPECTED = """
select c.id,
       (select count(*) from raw.orders o where o.user_id = c.id),
       coalesce((select round(sum(p.amount_cents) / 100.0, 2) from raw.payments p join raw.orders o on o.id = p.order_id
                 where o.user_id = c.id and p.status = 'success'), 0),
       (select min(order_date) from raw.orders o where o.user_id = c.id)
from raw.customers c order by 1
"""


@check("models/marts/customer_orders.sql exists")
def _(t):
    t.expect_equal(t.model(MODEL)["original_file_path"], "models/marts/customer_orders.sql", "model file")


@check("it depends on exactly stg_customers, stg_orders and stg_payments")
def _(t):
    t.expect_equal(
        t.depends_on(MODEL),
        {"model.stg_customers", "model.stg_orders", "model.stg_payments"},
        "customer_orders dependencies (from dbt's manifest)",
        "Import each with {{ ref('…') }}. Sources and hard-coded tables don't belong in a mart.",
    )


@check("the compiled SQL references the staging relations")
def _(t):
    sql = t.compiled_sql(MODEL)
    for m in ("stg_customers", "stg_orders", "stg_payments"):
        t.expect(f'"shopflow"."main"."{m}"' in sql, f"Compiled SQL doesn't reference {m}'s relation.")


@submit("dbt run --select +customer_orders succeeds on a fresh warehouse")
def _(t):
    r = t.dbt("run", "--select", f"+{MODEL}")
    t.expect("PASS=4" in r.out, "Expected 4 models to build (3 staging parents + customer_orders).")


@submit("it has the expected columns, one row per customer (including customers without orders)")
def _(t):
    t.expect_equal(t.model_columns(MODEL), COLUMNS, "columns")
    n, distinct = t.query(f"select count(*), count(distinct customer_id) from main.{MODEL}")[0]
    t.expect(
        n == distinct,
        f"{n - distinct} duplicate customer rows: a join is fanning out.",
        "Aggregate orders and payments per customer in CTEs *before* joining them to customers.",
    )
    t.expect_equal(n, 120, "row count", "Start from customers and LEFT JOIN, so customers without orders stay.")


@submit("number_of_orders, lifetime_value and first_order_date are right for every customer")
def _(t):
    got = t.query(
        f"select customer_id, number_of_orders, round(lifetime_value, 2), first_order_date from main.{MODEL} order by 1"
    )
    want = t.query(EXPECTED)
    for g, w in zip(got, want, strict=True):
        t.expect(
            g[1] == w[1],
            f"customer {w[0]}: expected {w[1]} orders, got {g[1]}.",
            "count(*) of stg_orders per customer, and coalesce to 0 for customers without orders.",
        )
        t.expect(
            float(g[2]) == float(w[2]),
            f"customer {w[0]}: expected lifetime_value {w[2]}, got {g[2]}.",
            "Only status = 'success' payments, in dollars, and coalesce to 0.",
        )
        t.expect(g[3] == w[3], f"customer {w[0]}: expected first_order_date {w[3]}, got {g[3]}.")
