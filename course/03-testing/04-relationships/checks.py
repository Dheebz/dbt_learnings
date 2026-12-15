from dbt_lessons.labkit import check, submit

EXPECTED = {
    ("stg_orders", "customer_id"): ("stg_customers", "customer_id"),
    ("stg_payments", "order_id"): ("stg_orders", "order_id"),
    ("stg_order_items", "order_id"): ("stg_orders", "order_id"),
    ("stg_order_items", "product_id"): ("stg_products", "product_id"),
}


@check("relationships tests on all four foreign keys, pointing the right way")
def _(t):
    for (model, col), (parent, field) in EXPECTED.items():
        tests = t.find_tests("relationships", model, col)
        t.expect(
            tests,
            f"No relationships test on {model}.{col}.",
            f"Test it on the CHILD ({model}.{col}), pointing to: ref('{parent}'), field: {field}",
        )
        kw = tests[0]["kwargs"]
        to = str(kw.get("to", "")).replace('"', "'").replace(" ", "")
        t.expect(
            to == f"ref('{parent}')" and kw.get("field") == field,
            f"{model}.{col} points to {kw.get('to')}.{kw.get('field')}, expected ref('{parent}').{field}.",
        )


@check("every foreign key is also not_null (nulls pass relationships)")
def _(t):
    for model, col in EXPECTED:
        t.expect(t.find_tests("not_null", model, col), f"No not_null test on {model}.{col}.")


@check("the parent model depends on the test, so dbt build orders it correctly")
def _(t):
    for (model, col), (parent, _field) in EXPECTED.items():
        test = t.find_tests("relationships", model, col)[0]
        node = t.manifest()["nodes"][test["id"]]
        deps = {d.split(".")[-1] for d in node["depends_on"]["nodes"]}
        t.expect({model, parent} <= deps, f"The test on {model}.{col} depends on {sorted(deps)}.")


@submit("they pass on a fresh warehouse")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build reported errors or warnings on clean data.")


@submit("a customer with no orders is fine (the test only looks one way)")
def _(t):
    t.execute("insert into raw.customers values (9001, 'New', 'Customer', 'new@example.com', '2025-12-01', 'GB')")
    outcomes = t.test_outcomes("test", "--select", "stg_orders")
    test = t.find_tests("relationships", "stg_orders", "customer_id")[0]
    t.expect_equal(outcomes[test["id"]]["status"], "pass", "relationships(stg_orders.customer_id) with a new customer")


@submit("they catch an orphaned order and a line for a product that doesn't exist")
def _(t):
    t.execute("insert into raw.orders values (9001, 999, date '2025-12-01', 'completed', now())")
    t.execute("insert into raw.order_items values (9001, 1, 99, 1, 1000)")
    outcomes = t.test_outcomes("test", "--select", "stg_orders", "stg_order_items")
    for model, col in (("stg_orders", "customer_id"), ("stg_order_items", "product_id")):
        test = t.find_tests("relationships", model, col)[0]
        got = outcomes.get(test["id"], {})
        t.expect(
            got.get("status") == "fail" and got.get("failures") == 1,
            f"After injecting one orphan, relationships({model}.{col}) reported {got}, expected 1 failure.",
        )
