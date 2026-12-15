from dbt_lessons.labkit import check, submit

COLUMNS = {
    "stg_customers": ["customer_id", "first_name", "last_name", "email", "signed_up_on", "country_code"],
    "customer_orders": [
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "first_order_date",
        "most_recent_order_date",
        "number_of_orders",
        "lifetime_value",
    ],
}


def norm(data_type: str | None) -> str:
    return "".join((data_type or "").lower().split())


@check("stg_customers and customer_orders document every column, and only real ones")
def _(t):
    for model, cols in COLUMNS.items():
        got = t.model(model)["columns"]
        ghosts = sorted(set(got) - set(cols))
        t.expect(
            not ghosts,
            f"{model} documents columns it doesn't have: {', '.join(ghosts)}",
            f"Its columns are: {', '.join(cols)}",
        )
        missing = [c for c in cols if not (got.get(c, {}).get("description") or "").strip()]
        t.expect(not missing, f"{model}: no description for {', '.join(missing)}")


@check("every one of those columns declares a data_type")
def _(t):
    for model, cols in COLUMNS.items():
        got = t.model(model)["columns"]
        untyped = [c for c in cols if not got[c].get("data_type")]
        t.expect(
            not untyped,
            f"{model}: no data_type for {', '.join(untyped)}",
            "Look the real types up: describe the relation, or let the contract error tell you.",
        )
    bad = {}
    for c, v in t.model("customer_orders")["columns"].items():
        dt = v.get("data_type") or ""
        if "(" in dt and ")" not in dt:
            bad[c] = dt
    t.expect(
        not bad,
        f"These data types were cut off at a comma: {bad}",
        "In flow style {name: x, data_type: decimal(12,2)} the comma ends the value. Use block style.",
    )


@check("customer_orders has an enforced contract, with lifetime_value as decimal(12,2)")
def _(t):
    m = t.model("customer_orders")
    t.expect(
        (m["config"].get("contract") or {}).get("enforced") is True,
        "customer_orders' contract isn't enforced.",
        "In its properties: config: {contract: {enforced: true}}",
    )
    t.expect_equal(norm(m["columns"]["lifetime_value"].get("data_type")), "decimal(12,2)", "lifetime_value data_type")


@submit("the project builds on a fresh warehouse, contract and all")
def _(t):
    t.dbt("build")


@submit("lifetime_value is really DECIMAL(12,2) in the warehouse, and still adds up")
def _(t):
    rows = t.query(
        "select data_type from information_schema.columns "
        "where table_name = 'customer_orders' and column_name = 'lifetime_value'"
    )
    t.expect_equal(rows[0][0] if rows else None, "DECIMAL(12,2)", "warehouse type of lifetime_value")
    got = t.query("select sum(lifetime_value) from main.customer_orders")[0][0]
    want = t.query("select sum(amount_cents) / 100 from raw.payments where status = 'success'")[0][0]
    t.expect(abs(float(got) - float(want)) < 0.005, f"sum(lifetime_value) is {got}, expected {want}.")


@submit("the contract really protects consumers: an unexpected column breaks the build")
def _(t):
    path = t.project / "models" / "marts" / "customer_orders.sql"
    original = path.read_text()
    try:
        path.write_text(f"select *, 1 as surprise_column from (\n{original}\n) as with_surprise\n")
        r = t.dbt("run", "--select", "customer_orders", expect_ok=False)
        t.expect(
            not r.ok and "surprise_column" in r.out,
            "Adding a column to customer_orders didn't break its build, so the contract isn't enforcing anything.",
        )
    finally:
        path.write_text(original)
