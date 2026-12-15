from dbt_lessons.labkit import check, submit


def snap(t) -> dict:
    node = t.manifest()["nodes"].get("snapshot.shopflow.orders_snapshot")
    t.expect(
        node,
        "dbt doesn't see a snapshot called orders_snapshot.",
        "Define it under `snapshots:` in snapshots/_snapshots.yml.",
    )
    return node


@check("orders_snapshot snapshots the shop.orders source")
def _(t):
    t.expect_equal(snap(t)["depends_on"]["nodes"], ["source.shopflow.shop.orders"], "orders_snapshot reads")


@check("it uses the timestamp strategy on id and _etl_loaded_at")
def _(t):
    c = snap(t)["config"]
    t.expect_equal(c.get("strategy"), "timestamp", "strategy")
    t.expect_equal(c.get("unique_key"), "id", "unique_key (the raw table's key)")
    t.expect_equal(c.get("updated_at"), "_etl_loaded_at", "updated_at")


@check("it's documented, and each version is tested to be unique")
def _(t):
    n = snap(t)
    t.expect(n["description"].strip(), "orders_snapshot has no description.")
    tests = [
        x
        for x in t.data_tests()
        if x["column"] == "dbt_scd_id"
        and "snapshot.shopflow.orders_snapshot" in t.manifest()["nodes"][x["id"]]["depends_on"]["nodes"]
    ]
    t.expect({x["type"] for x in tests} >= {"unique", "not_null"}, "Test dbt_scd_id with unique and not_null.")


@check("you've taken a snapshot: main.orders_snapshot exists in your warehouse")
def _(t):
    t.expect(
        t.relation_type("main", "orders_snapshot"), "No main.orders_snapshot in your warehouse.", "Run: dbt snapshot"
    )


@submit("the first snapshot records every order once, all current")
def _(t):
    t.dbt("build")
    rows = t.query("select count(*), count(*) filter (where dbt_valid_to is null) from main.orders_snapshot")[0]
    t.expect_equal(rows, (400, 400), "(rows, current rows) after the first snapshot")


@submit("the next snapshot records a change, a new order, and keeps the history")
def _(t):
    t.execute("update raw.orders set status = 'Completed', _etl_loaded_at = timestamp '2026-01-05 10:00' where id = 2")
    t.execute("insert into raw.orders values (9001, 5, date '2026-01-05', 'placed', timestamp '2026-01-05 11:00')")
    t.dbt("snapshot")
    versions = t.query(
        "select status, dbt_valid_to is null as is_current from main.orders_snapshot"
        " where id = 2 order by dbt_valid_from"
    )
    t.expect_equal(versions, [("SHIPPED", False), ("Completed", True)], "the versions of order 2 (status, current?)")
    t.expect_equal(t.query("select count(*) from main.orders_snapshot")[0][0], 402, "rows after the second snapshot")


@submit("…and, as the timestamp strategy promises, ignores changes that don't bump _etl_loaded_at")
def _(t):
    t.execute("update raw.orders set status = 'cancelled' where id = 3")
    t.dbt("snapshot")
    t.expect_equal(
        t.query("select count(*) from main.orders_snapshot where id = 3")[0][0],
        1,
        "versions of order 3 (its status changed, but _etl_loaded_at didn't)",
    )
