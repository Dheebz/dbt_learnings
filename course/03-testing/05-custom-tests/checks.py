from dbt_lessons.labkit import check, submit

SINGULAR = "tests/assert_orders_are_paid_in_full.sql"
NON_NEGATIVE = [
    ("stg_payments", "amount"),
    ("stg_products", "price"),
    ("stg_order_items", "quantity"),
    ("stg_order_items", "unit_price"),
]


def singular(t) -> dict:
    found = [x for x in t.data_tests() if x["type"] == "singular" and x["path"] == SINGULAR]
    t.expect(found, f"dbt doesn't see a singular test at {SINGULAR}.", "Singular tests are .sql files under tests/.")
    return found[0]


@check("the singular test reads orders, items and payments through ref()")
def _(t):
    test = singular(t)
    deps = {d.split(".")[-1] for d in t.manifest()["nodes"][test["id"]]["depends_on"]["nodes"]}
    want = {"stg_orders", "stg_order_items", "stg_payments"}
    t.expect(want <= deps, f"The test depends on {sorted(deps)}, expected {sorted(want)}.", "Use {{ ref(...) }}.")
    sql = t.sql(SINGULAR).lower()
    t.expect("todo" not in sql, "The singular test is still the starter placeholder.")


@check("non_negative is a generic test in tests/generic/")
def _(t):
    macros = t.manifest()["macros"]
    m = macros.get("macro.shopflow.test_non_negative")
    t.expect(
        m,
        "No generic test called non_negative.",
        "In tests/generic/non_negative.sql: {% test non_negative(model, column_name) %}",
    )
    t.expect(
        m["original_file_path"].startswith("tests/generic/"),
        f"non_negative is defined in {m['original_file_path']}.",
        "Keep generic tests in tests/generic/.",
    )
    t.expect("todo" not in m["macro_sql"].lower(), "non_negative is still the starter placeholder.")


@check("non_negative is applied to amounts, prices and quantities")
def _(t):
    for model, col in NON_NEGATIVE:
        t.expect(t.find_tests("non_negative", model, col), f"No non_negative test on {model}.{col}.")


@submit("all tests pass on a fresh warehouse")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build reported errors or warnings on clean data.")


@submit("the singular test catches an order that was underpaid by one unit")
def _(t):
    t.execute(
        "update raw.payments set amount_cents = amount_cents - 100 "
        "where id = (select min(id) from raw.payments where status = 'success')"
    )
    outcomes = t.test_outcomes("test", "--select", "test_type:singular")
    got = outcomes.get(singular(t)["id"], {})
    t.expect(
        got.get("status") == "fail" and got.get("failures") == 1,
        f"With one payment 1.00 short, the singular test reported {got}, expected exactly 1 failing order.",
    )


@submit("non_negative catches a negative quantity")
def _(t):
    t.execute(
        "insert into raw.order_items "
        "select 9001, (select min(id) from raw.orders where lower(status) = 'placed'), 1, -1, 2900"
    )
    outcomes = t.test_outcomes("test", "--select", "stg_order_items")
    for col, want in (("quantity", "fail"), ("unit_price", "pass")):
        test = t.find_tests("non_negative", "stg_order_items", col)[0]
        got = outcomes.get(test["id"], {})
        t.expect(got.get("status") == want, f"non_negative(stg_order_items.{col}) reported {got}, expected {want}.")
