import re

from dbt_lessons.labkit import check, submit

# Every test from lessons 3.1 to 3.5 must survive the drill: the fix is never "delete the test".
MUST_KEEP = [
    ("unique", "stg_customers", "customer_id"),
    ("accepted_values", "stg_orders", "status"),
    ("relationships", "stg_orders", "customer_id"),
    ("unique", "customer_orders", "customer_id"),
    ("relationships", "stg_payments", "order_id"),
]


def rel_test(t) -> dict:
    return t.find_tests("relationships", "stg_orders", "customer_id")[0]


@check("no test was deleted to make the build pass")
def _(t):
    for kind, model, col in MUST_KEEP:
        t.expect(
            t.find_tests(kind, model, col),
            f"The {kind} test on {model}.{col} is gone.",
            "Deleting a failing test hides the problem. Restore it and respond to the failure instead.",
        )
    t.expect(len(t.data_tests()) >= 37, f"Only {len(t.data_tests())} tests left; lesson 3.5 ended with 37.")


@check("stg_customers keeps one row per customer_id")
def _(t):
    sql = t.model_sql("stg_customers").lower()
    t.expect(
        "row_number" in sql or "distinct" in sql,
        "stg_customers doesn't deduplicate anything.",
        "qualify row_number() over (partition by customer_id order by …) = 1",
    )


@check("'refunded' is an accepted, documented order status")
def _(t):
    values = t.find_tests("accepted_values", "stg_orders", "status")[0]["kwargs"].get("values") or []
    t.expect("refunded" in values, f"accepted_values on stg_orders.status is {values}.", "Refunds are real: add it.")
    t.expect_equal(len(values), 6, "number of accepted order statuses")
    doc = next(d for d in t.manifest()["docs"].values() if d["name"] == "order_status")["block_contents"]
    t.expect("refunded" in doc, "The order_status doc block doesn't explain `refunded`.", "Docs change with the data.")


@check("orphaned orders warn, but a flood of them still fails")
def _(t):
    cfg = rel_test(t)["config"]
    t.expect(
        str(cfg.get("severity")).lower() == "error",
        f"The relationships test has severity {cfg.get('severity')}: it can never fail the build now.",
        "Keep severity error and use thresholds: warn_if: '>0', error_if: '>10'.",
    )
    m = re.fullmatch(r">\s*(\d+)", str(cfg.get("error_if", "")).strip())
    t.expect(
        m and 1 <= int(m.group(1)) <= 50,
        f"error_if is {cfg.get('error_if')!r}. One orphan should only warn, but a flood (say >10) must fail.",
    )
    t.expect_equal(
        str(cfg.get("warn_if", "")).replace(" ", ""), ">0", "warn_if of relationships(stg_orders.customer_id)"
    )


@check("tests store their failures")
def _(t):
    t.expect(rel_test(t)["config"].get("store_failures") is True, "store_failures isn't on for your tests.")


@submit("on the bad load, dbt build has no errors and exactly one deliberate warning")
def _(t):
    outcomes = t.test_outcomes("build")
    bad = {i.split(".")[2]: o["status"] for i, o in outcomes.items() if o["status"] in {"fail", "error", "skipped"}}
    t.expect(not bad, f"Still failing on the bad data: {bad}")
    warns = {i.split(".")[2]: o["failures"] for i, o in outcomes.items() if o["status"] == "warn"}
    t.expect_equal(
        warns,
        {rel_test(t)["name"]: 1},
        "tests that warned (only the orphan check should, with 1 failure)",
    )


@submit("customer 42 is counted once, and the refund shows up in revenue_by_status")
def _(t):
    t.expect_equal(t.query("select count(*) from main.stg_customers")[0][0], 120, "customers in stg_customers")
    t.expect_equal(
        t.query("select count(*) from main.customer_orders where customer_id = 42")[0][0],
        1,
        "rows for customer 42 in customer_orders",
    )
    statuses = {r[0] for r in t.query("select status from main.revenue_by_status")}
    t.expect("refunded" in statuses, f"revenue_by_status has {sorted(statuses)}.")


@submit("the evidence is stored: the orphaned order is in the failures table")
def _(t):
    rel = rel_test(t)
    relation = t.manifest()["nodes"][rel["id"]].get("relation_name")
    t.expect(relation, "The relationships test has no failures table.", "Turn on store_failures.")
    rows = t.query(f"select * from {relation}")
    t.expect(len(rows) == 1 and 999 in rows[0], f"{relation} contains {rows}, expected the one row for customer 999.")


@submit("back on clean data, everything passes with no warnings")
def _(t):
    t.reload_raw("raw")
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build on clean data reported errors or warnings.")
