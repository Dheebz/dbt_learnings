import re

from dbt_lessons.labkit import check, submit

MODEL = "revenue_by_status"
EXPECTED = """
select lower(o.status) as status, count(distinct o.id) as orders, sum(p.amount_cents) / 100.0 as revenue
from raw.orders o join raw.payments p on p.order_id = o.id
where p.status = 'success' group by 1 order by revenue desc
"""


def ctes(sql: str) -> list[str]:
    return [m.group(1).lower() for m in re.finditer(r"(?:\bwith\b|,)\s*(\w+)\s+as\s*\(", sql, re.I)]


@check("dbt finds models/revenue_by_status.sql")
def _(t):
    t.expect_equal(t.model(MODEL)["original_file_path"], "models/revenue_by_status.sql", "model file")


@check("it's structured as CTEs: orders, payments, successful_payments, final")
def _(t):
    sql = t.model_sql(MODEL)
    found = ctes(sql)
    t.expect(sql.strip().lower().startswith("with"), "The model doesn't start with `with`: it isn't using CTEs.")
    for name in ("orders", "payments", "successful_payments", "final"):
        t.expect(name in found, f"No CTE called `{name}` (found: {', '.join(found) or 'none'}).")
    t.expect(re.search(r"select\s+\*\s+from\s+final\b", sql, re.I), "The model should end with `select * from final`.")


@check("successful_payments filters on status = 'success'")
def _(t):
    body = re.search(r"successful_payments\s+as\s*\((.*?)\)\s*,", t.model_sql(MODEL), re.I | re.S)
    t.expect(body and "'success'" in body.group(1), "The successful_payments CTE should keep only status = 'success'.")


@check("you've built it: main.revenue_by_status exists in your warehouse")
def _(t):
    t.expect(
        t.relation_type("main", MODEL),
        "revenue_by_status isn't in your warehouse yet.",
        "dbt run --select revenue_by_status",
    )


@submit("dbt run --select revenue_by_status succeeds on a fresh warehouse")
def _(t):
    t.dbt("run", "--select", MODEL)


@submit("it returns the same rows as lesson 0.1's query")
def _(t):
    t.expect_equal(t.model_columns(MODEL), ["status", "orders", "revenue"], "columns")
    got = t.query(f"select status, orders, round(revenue, 2) from main.{MODEL} order by revenue desc")
    want = t.query(f"select status, orders, round(revenue, 2) from ({EXPECTED}) order by revenue desc")
    t.expect(
        got == want,
        f"Rows differ.\nexpected: {want}\ngot:      {got}",
        "Count distinct orders, only successful payments, and divide cents by 100.0.",
    )
