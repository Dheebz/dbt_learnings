from dbt_lessons.labkit import check, submit

CURRENT = "select count(*) from main.stg_payments where status = 'success'"


def count(t) -> int:
    return t.query("select count(*) from main.successful_payments")[0][0]


@check("successful_payments is incremental, keyed on payment_id")
def _(t):
    c = t.model("successful_payments")["config"]
    t.expect_equal(c["materialized"], "incremental", "successful_payments' materialisation")
    t.expect_equal(c.get("unique_key"), "payment_id", "unique_key", "Without it, a reprocessed payment is duplicated.")


@check("it filters to new rows only when running incrementally")
def _(t):
    code = t.model_sql("successful_payments")
    t.expect("is_incremental()" in code, "There's no {% if is_incremental() %} block: every run processes everything.")
    t.expect(
        "{{ this }}" in code.replace("{{this}}", "{{ this }}"),
        "The incremental filter should compare with what's already loaded: (select max(created_at) from {{ this }}).",
    )
    t.expect_equal(
        t.depends_on("successful_payments"), {"model.stg_payments", "model.int_orders"}, "successful_payments' parents"
    )


@check("it's documented, and payment_id is tested")
def _(t):
    t.expect(t.model("successful_payments")["description"].strip(), "successful_payments has no description.")
    for kind in ("unique", "not_null"):
        t.expect(
            t.find_tests(kind, model="successful_payments", column="payment_id"),
            f"successful_payments.payment_id has no {kind} test.",
        )


@submit("the first run builds every successful payment")
def _(t):
    t.dbt("build", "--select", "+successful_payments", "--indirect-selection", "cautious", what="the first build")
    t.expect_equal(count(t), t.query(CURRENT)[0][0], "rows in successful_payments")


@submit("the next run adds new and late payments, updates a corrected one, and leaves old rows alone")
def _(t):
    newest = "(select max(created_at) from raw.payments where status = 'success')"
    oldest_id = t.query("select id from raw.payments where status = 'success' order by created_at, id limit 1")[0][0]
    newest_id = t.query(f"select id from raw.payments where status = 'success' and created_at = {newest}")[0][0]
    # A correction to a recent payment, a new payment, one that arrived a day late, and an old one deleted
    # from the source: an incremental run doesn't look back far enough to notice that.
    t.execute(f"update raw.payments set amount_cents = 12345 where id = {newest_id}")
    t.execute(
        f"insert into raw.payments select 9001, 1, 'card', 'success', 5000, {newest} + interval 1 hour"
        f" union all select 9002, 2, 'paypal', 'success', 2500, {newest} - interval 1 day"
    )
    t.execute(f"delete from raw.payments where id = {oldest_id}")
    before = count(t)
    t.dbt("build", "--select", "successful_payments", what="the incremental run")
    t.expect_equal(count(t), before + 2, "rows after the incremental run (2 new, nothing duplicated)")
    rows = dict(t.query("select payment_id, amount from main.successful_payments where payment_id in (9001, 9002)"))
    t.expect_equal(sorted(rows), [9001, 9002], "new payments loaded (including the late one)")
    amount = t.query(f"select amount from main.successful_payments where payment_id = {newest_id}")[0][0]
    t.expect_equal(float(amount), 123.45, f"payment {newest_id}'s amount after it was corrected")
    t.expect(
        t.query(f"select count(*) from main.successful_payments where payment_id = {oldest_id}")[0][0] == 1,
        "The incremental run rebuilt the whole table: the deleted old payment is gone.",
        "On an incremental run, select only recent rows: {% if is_incremental() %} ... {% endif %}.",
    )
    t.data["oldest"] = oldest_id


@submit("--full-refresh rebuilds it from scratch")
def _(t):
    t.dbt("run", "--select", "successful_payments", "--full-refresh", what="the full refresh")
    t.expect_equal(count(t), t.query(CURRENT)[0][0], "rows after --full-refresh")
    gone = t.query(f"select count(*) from main.successful_payments where payment_id = {t.data['oldest']}")[0][0]
    t.expect_equal(gone, 0, "rows for the payment deleted from the source, after --full-refresh")
