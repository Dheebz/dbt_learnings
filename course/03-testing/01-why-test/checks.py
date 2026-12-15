from dbt_lessons.labkit import check, submit

KEYS = [("stg_customers", "customer_id"), ("stg_orders", "order_id")]


@check("unique and not_null are declared on both primary keys")
def _(t):
    for model, col in KEYS:
        for kind in ("unique", "not_null"):
            t.expect(
                t.find_tests(kind, model, col),
                f"No `{kind}` test on {model}.{col}.",
                f"Under {model} → columns → - name: {col} → data_tests: [unique, not_null]",
            )


@check("the tests are under data_tests: (the dbt 1.8+ name)")
def _(t):
    raw = t.read("models/staging/_staging__models.yml")
    t.expect(
        "data_tests:" in raw,
        "Your tests are declared with `tests:`. It still works, but dbt now calls them `data_tests:`.",
        "Rename `tests:` to `data_tests:` (unit tests are a different thing, with their own key).",
    )


@submit("all four tests pass on a fresh warehouse")
def _(t):
    t.dbt("run")
    outcomes = t.test_outcomes("test", "--select", "stg_customers", "stg_orders")
    mine = {x["id"] for model, col in KEYS for x in t.data_tests() if x["model"] == model and x["column"] == col}
    bad = {i.split(".")[2]: o["status"] for i, o in outcomes.items() if i in mine and o["status"] != "pass"}
    t.expect(not bad, f"Not passing on clean data: {bad}")


@submit("they catch a duplicate customer (the EL tool re-synced one)")
def _(t):
    t.execute("insert into raw.customers select * from raw.customers where id = 42")
    outcomes = t.test_outcomes("test", "--select", "stg_customers")
    test = t.find_tests("unique", "stg_customers", "customer_id")[0]
    got = outcomes.get(test["id"], {})
    t.expect(
        got.get("status") == "fail" and got.get("failures") == 1,
        f"With customer 42 loaded twice, unique(customer_id) reported {got}, expected 1 failure.",
    )


@submit("they catch an order with no id")
def _(t):
    t.execute("insert into raw.orders values (null, 1, date '2025-12-01', 'placed', now())")
    outcomes = t.test_outcomes("test", "--select", "stg_orders")
    test = t.find_tests("not_null", "stg_orders", "order_id")[0]
    got = outcomes.get(test["id"], {})
    t.expect(got.get("status") == "fail", f"With a null order id, not_null(order_id) reported {got}.")
