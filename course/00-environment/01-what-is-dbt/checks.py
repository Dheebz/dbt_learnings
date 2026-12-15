from dbt_lessons.labkit import check, submit

QUERY = "explore/revenue_by_status.sql"
EXPECTED = """
select lower(o.status) as status, count(distinct o.id) as orders, sum(p.amount_cents) / 100.0 as revenue
from raw.orders o join raw.payments p on p.order_id = o.id
where p.status = 'success' group by 1 order by revenue desc
"""


@check("the raw data is loaded into your warehouse")
def _(t):
    t.path("warehouse/shopflow.duckdb", base="workspace", fix="Run: mise run lab:load")
    tables = {r[0] for r in t.query("select table_name from information_schema.tables where table_schema = 'raw'")}
    missing = {"customers", "orders", "order_items", "products", "payments"} - tables
    t.expect(not missing, f"raw schema is missing: {', '.join(sorted(missing))}", "Run: mise run lab:load")


@check("explore/revenue_by_status.sql reads raw.orders and raw.payments")
def _(t):
    sql = t.sql(QUERY, base="workspace").lower()
    for table in ("raw.orders", "raw.payments"):
        t.expect(table in sql, f"Your query doesn't mention {table}.", "Join raw.payments to raw.orders.")
    t.expect(
        "'success'" in sql,
        "Only successful payments should count, but the query never filters on 'success'.",
        "Add: where p.status = 'success'",
    )


@submit("your query runs on a fresh warehouse")
def _(t):
    sql = t.sql(QUERY, base="workspace").strip().rstrip(";")
    try:
        t.data["rows"] = t.query(f"select * from ({sql})")
        t.data["cols"] = [r[0] for r in t.query(f"describe select * from ({sql})")]
    except Exception as e:  # duckdb errors (syntax, unknown column, ...)
        t.fail(f"DuckDB couldn't run your query:\n{e}", "Run it in `mise run lab:sql` to iterate on the error.")


@submit("it returns exactly the columns status, orders, revenue")
def _(t):
    t.expect_equal(
        t.data["cols"],
        ["status", "orders", "revenue"],
        "Column names (in order)",
        "Alias each expression: `... as status`, `... as orders`, `... as revenue`.",
    )


@submit("every row matches the expected answer, sorted by revenue")
def _(t):
    want = t.query(EXPECTED)
    got = t.data["rows"]
    t.expect(
        len(got) == len(want),
        f"Expected {len(want)} rows (one per status with successful payments), got {len(got)}.",
        "Group by the lowercased status, and only join successful payments.",
    )
    for (gs, go, gr), (ws, wo, wr) in zip(got, want, strict=True):
        t.expect(
            gs == ws,
            f"Row order/status mismatch: expected '{ws}', got '{gs}'.",
            "Sort with `order by revenue desc`, and lowercase the status.",
        )
        t.expect(
            go == wo,
            f"'{ws}': expected {wo} orders, got {go}.",
            "Use count(distinct o.id): orders with a retried payment have two payment rows.",
        )
        t.expect(
            abs(float(gr) - float(wr)) < 0.01,
            f"'{ws}': expected revenue {float(wr):.2f}, got {float(gr):.2f}.",
            "Revenue is in dollars (divide cents by 100.0) and counts only status = 'success'.",
        )
