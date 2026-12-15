from dbt_lessons.labkit import check, submit

EXPECTED = {
    ("stg_orders", "status"): ["placed", "shipped", "completed", "returned", "cancelled"],
    ("stg_payments", "payment_method"): ["card", "paypal", "gift_card", "bank_transfer"],
    ("stg_payments", "status"): ["success", "failed"],
}


@check("accepted_values on order status, payment method and payment status")
def _(t):
    for (model, col), want in EXPECTED.items():
        tests = t.find_tests("accepted_values", model, col)
        t.expect(tests, f"No accepted_values test on {model}.{col}.")
        values = tests[0]["kwargs"].get("values") or []
        nonstr = [v for v in values if not isinstance(v, str)]
        t.expect(not nonstr, f"{model}.{col}: these values aren't strings: {nonstr}", 'Quote them: ["…", "…"]')
        t.expect_equal(sorted(values), sorted(want), f"accepted values of {model}.{col}")


@check("arguments are nested under arguments: (no deprecation warning)")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    t.expect(
        "MissingArgumentsPropertyInGenericTestDeprecation" not in r.out,
        "Some test arguments sit directly under the test name.",
        "Nest them: - accepted_values: {arguments: {values: [...]}}",
    )


@submit("they pass on a fresh warehouse")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build reported errors or warnings on clean data.")


@submit("they catch a brand-new order status and an unknown payment method")
def _(t):
    t.execute("insert into raw.orders values (9001, 5, date '2025-12-01', 'Refunded', now())")
    t.execute("insert into raw.payments values (9001, 9001, 'crypto', 'success', 1500, now())")
    outcomes = t.test_outcomes("test", "--select", "stg_orders", "stg_payments")
    for model, col in (("stg_orders", "status"), ("stg_payments", "payment_method")):
        test = t.find_tests("accepted_values", model, col)[0]
        got = outcomes.get(test["id"], {})
        t.expect(got.get("status") == "fail", f"After the injected row, accepted_values({model}.{col}) reported {got}.")
    test = t.find_tests("accepted_values", "stg_payments", "status")[0]
    t.expect_equal(outcomes[test["id"]]["status"], "pass", "accepted_values(stg_payments.status) (its value was fine)")
