from dbt_lessons.labkit import check, submit

GRAIN = {
    "stg_customers": "customer_id",
    "stg_orders": "order_id",
    "stg_payments": "payment_id",
    "stg_products": "product_id",
    "stg_order_items": "order_item_id",
    "customer_orders": "customer_id",
    "orders_per_day": "order_date",
    "revenue_by_status": "status",
    "product_sales": "product_id",
}


def outcome(t, outcomes, kind, model, column):
    test = t.find_tests(kind, model, column)[0]
    return outcomes.get(test["id"], {})


@check("every model's grain is tested with unique and not_null")
def _(t):
    for model, col in GRAIN.items():
        for kind in ("unique", "not_null"):
            t.expect(
                t.find_tests(kind, model, col),
                f"No `{kind}` test on {model}.{col}: the column that one row of {model} is 'one of'.",
                "Add it under that column's data_tests:. If the column has no entry yet, add one.",
            )


@check("stg_orders.customer_id and order_date can't be null")
def _(t):
    for col in ("customer_id", "order_date"):
        t.expect(t.find_tests("not_null", "stg_orders", col), f"No not_null test on stg_orders.{col}.")


@check("customer_orders.first_order_date: not_null only where the customer has ordered")
def _(t):
    tests = t.find_tests("not_null", "customer_orders", "first_order_date")
    t.expect(tests, "No not_null test on customer_orders.first_order_date.")
    where = (tests[0]["config"].get("where") or "").replace(" ", "").lower()
    t.expect(
        "number_of_orders>0" in where,
        f"Its `where` is {tests[0]['config'].get('where')!r}: customers who never ordered"
        " have a null date, legitimately.",
        'Give the test a config: where: "number_of_orders > 0"',
    )


@check("a missing country_code only warns")
def _(t):
    tests = t.find_tests("not_null", "stg_customers", "country_code")
    t.expect(tests, "No not_null test on stg_customers.country_code.")
    t.expect_equal(
        str(tests[0]["config"].get("severity")).lower(), "warn", "severity of not_null(stg_customers.country_code)"
    )


@submit("dbt build passes on a fresh warehouse, every test included")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build reported errors or warnings on clean data.")


@submit("a duplicated product is caught in staging AND in the mart it fans out into")
def _(t):
    t.execute("insert into raw.products select * from raw.products where id = 3")
    t.dbt("run", "--select", "product_sales")
    outcomes = t.test_outcomes("test", "--select", "stg_products", "product_sales")
    for model in ("stg_products", "product_sales"):
        got = outcome(t, outcomes, "unique", model, "product_id")
        t.expect(
            got.get("status") == "fail", f"With product 3 loaded twice, unique({model}.product_id) reported {got}."
        )


@submit("a customer with no country warns, but doesn't fail the build")
def _(t):
    t.execute("insert into raw.customers values (9001, 'Test', 'User', 'test@example.com', '2025-06-01', null)")
    outcomes = t.test_outcomes("test", "--select", "stg_customers")
    got = outcome(t, outcomes, "not_null", "stg_customers", "country_code")
    t.expect_equal(got.get("status"), "warn", "status of not_null(country_code) with one missing country")
