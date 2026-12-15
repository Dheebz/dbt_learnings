import re

from dbt_lessons.labkit import check, submit

STATUSES = ["placed", "shipped", "completed", "returned", "cancelled", "refunded"]
METHODS = ["card", "paypal", "gift_card", "bank_transfer"]


@check("pivot_sum is a macro taking column, values, then_value=1 and suffix=''")
def _(t):
    m = t.manifest()["macros"].get("macro.shopflow.pivot_sum")
    t.expect(m, "No macro called pivot_sum.", "Define it in macros/pivot_sum.sql.")
    sig = re.search(r"macro\s+pivot_sum\s*\(([^)]*)\)", m["macro_sql"])
    args = [a.strip().replace(" ", "").replace('"', "'") for a in sig.group(1).split(",")]
    t.expect_equal(args, ["column", "values", "then_value=1", "suffix=''"], "pivot_sum arguments")
    t.expect(re.search(r"\{%-?\s*for\b", m["macro_sql"]), "pivot_sum has no loop: it should generate its columns.")
    t.expect(m["description"].strip(), "pivot_sum isn't documented in macros/_macros.yml.")


@check("pivot_sum generates exactly the SQL it promises")
def _(t):
    r = t.dbt(
        "compile",
        "--quiet",
        "--inline",
        "select {{ pivot_sum('status', ['placed', 'shipped'], suffix='_orders') }} from x",
    )
    sql = " ".join(r.out.split()).lower()
    for v in ("placed", "shipped"):
        want = f"sum(case when status = '{v}' then 1 else 0 end) as {v}_orders"
        t.expect(want in sql, f"Expected the compiled SQL to contain: {want}\ngot: {sql[-300:]}")
    t.expect("shipped_orders from x" in sql, "There's a comma after the last column: use loop.last.")


@check("order_payments and daily_order_statuses both use it, driven by vars")
def _(t):
    op = t.model_sql("order_payments")
    t.expect(re.search(r"pivot_sum\(\s*['\"]payment_method['\"]", op), "order_payments doesn't call pivot_sum.")
    t.expect(
        not re.search(r"\{%-?\s*for\s+\w+\s+in\s+payment_methods\s*%\}\s*sum", op),
        "order_payments still hand-loops its sums.",
    )
    ds = t.model_sql("daily_order_statuses")
    t.expect(
        re.search(r"pivot_sum\(\s*['\"]status['\"]\s*,\s*var\(\s*['\"]order_statuses['\"]", ds),
        "daily_order_statuses should call pivot_sum('status', var('order_statuses'), …).",
    )
    t.expect_equal(t.yaml("dbt_project.yml").get("vars", {}).get("order_statuses"), STATUSES, "vars.order_statuses")


@check("daily_order_statuses has a tested grain")
def _(t):
    for kind in ("unique", "not_null"):
        t.expect(
            t.find_tests(kind, "daily_order_statuses", "order_date"), f"No {kind} on daily_order_statuses.order_date."
        )


@check("dbt accepts the macro docs (argument names and types match)")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    bad = [ln.split("]: ")[-1] for ln in r.out.splitlines() if "for macro" in ln and "yaml" in ln]
    t.expect(
        not bad,
        "\n".join(bad),
        "Argument names must match the macro's signature, in order. Valid types: string, integer, float, "
        "bool, any, relation, column, list[string], dict[string, any], optional[...].",
    )


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("order_payments is unchanged, and daily_order_statuses adds up")
def _(t):
    cols = ["order_id", *[f"{m}_amount" for m in METHODS], "total_amount", "main_payment_method"]
    t.expect_equal(t.model_columns("order_payments"), cols, "columns of order_payments")
    want = ["order_date", *[f"{s}_orders" for s in STATUSES], "total_orders"]
    t.expect_equal(t.model_columns("daily_order_statuses"), want, "columns of daily_order_statuses")
    off = t.query(
        "select count(*) from main.daily_order_statuses where total_orders <> "
        + " + ".join(f"{s}_orders" for s in STATUSES)
    )[0][0]
    t.expect_equal(off, 0, "days whose status columns don't add up to total_orders")
    for s in ("completed", "cancelled"):
        got = t.query(f"select sum({s}_orders) from main.daily_order_statuses")[0][0]
        exp = t.query(f"select count(*) from raw.orders where lower(status) = '{s}'")[0][0]
        t.expect_equal(got, exp, f"total {s} orders")
