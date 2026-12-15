import re

from dbt_lessons.labkit import Fail, check, submit

METHODS = ["bank_transfer", "card", "gift_card", "paypal"]
PARENTS = {"customer_orders", "stg_customers", "stg_payments", "stg_orders"}


@check("dbt can parse the project (run_query is guarded by execute)")
def _(t):
    try:
        t.manifest()
    except Fail as e:
        if "has no attribute" in e.msg:
            t.fail(
                "Parsing failed inside column_values: at parse time run_query() returns None.\n" + e.msg,
                "Return early unless dbt is executing: {% if not execute %}{{ return([]) }}{% endif %}",
            )
        if "which was not found" in e.msg:
            t.fail(
                "A ref() to a model that doesn't exist is still being rendered.\n" + e.msg,
                "Jinja inside a -- SQL comment still runs. Use a Jinja comment {# … #} (and drop the braces).",
            )
        raise
    sql = t.manifest()["macros"]["macro.shopflow.column_values"]["macro_sql"]
    t.expect("execute" in sql, "column_values doesn't check `execute` before calling run_query.")


@check("top_customers depends only on the models it really reads")
def _(t):
    deps = {d.split(".")[-1] for d in t.model("top_customers")["depends_on"]["nodes"]}
    ghost = deps - PARENTS
    t.expect(
        not ghost,
        f"top_customers depends on {sorted(ghost)}, which it doesn't read.",
        "A ref() inside a -- comment still creates a dependency. Use {# … #}.",
    )
    t.expect_equal(deps, PARENTS, "top_customers' parents")


@check("the compiled SQL filters on the string 'GB', not a column called GB")
def _(t):
    sql = t.compiled_sql("top_customers")
    t.data["compiled"] = sql
    t.expect(
        re.search(r"country_code\s*=\s*'GB'", sql),
        "The compiled filter isn't country_code = 'GB'.",
        "Jinja outputs bare text: put SQL quotes around the expression, '{{ var(...) }}'.",
    )


@check("the compiled final CTE is clean: no whitespace-only lines from the loop")
def _(t):
    sql = t.data["compiled"]
    final = sql[sql.find("final as") :]
    for m in METHODS:
        t.expect(f"as {m}_amount" in final, f"No {m}_amount column in the compiled final CTE.")
    blank = [i for i, line in enumerate(final.splitlines()) if line and not line.strip()]
    t.expect(
        not blank,
        f"The compiled final CTE has {len(blank)} whitespace-only lines, left by the for/endfor tags.",
        "Trim them with {%- for … %} and {%- endfor %}, then read target/compiled/… again.",
    )


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("top_customers is the right ten GB customers, with one column per payment method")
def _(t):
    cols = t.model_columns("top_customers")
    want_cols = [
        "customer_id",
        "first_name",
        "last_name",
        "country_code",
        "lifetime_value",
        *[f"{m}_amount" for m in METHODS],
        "number_of_orders",
    ]
    t.expect_equal(cols, want_cols, "columns of top_customers")
    got = [r[0] for r in t.query("select customer_id from main.top_customers order by lifetime_value desc")]
    want = [
        r[0]
        for r in t.query(
            "select c.customer_id from main.customer_orders c join main.stg_customers s using (customer_id) "
            "where s.country_code = 'GB' order by c.lifetime_value desc limit 10"
        )
    ]
    t.expect_equal(sorted(got), sorted(want), "the ten GB customers")


@submit("--vars focus_country switches the country")
def _(t):
    t.dbt("run", "--select", "top_customers", "--vars", "{focus_country: SE}")
    countries = {r[0] for r in t.query("select distinct country_code from main.top_customers")}
    t.expect_equal(countries, {"SE"}, "countries in top_customers with focus_country: SE")


@submit("a brand-new payment method gets its own column, with no code change")
def _(t):
    t.execute(
        "insert into raw.payments select 9001, o.id, 'apple_pay', 'success', 5000, now() "
        "from raw.orders o join raw.customers c on c.id = o.user_id where c.country_code = 'GB' limit 1"
    )
    t.dbt("run", "--select", "top_customers")
    t.expect(
        "apple_pay_amount" in t.model_columns("top_customers"),
        "After an apple_pay payment appeared, top_customers didn't grow an apple_pay_amount column.",
    )
