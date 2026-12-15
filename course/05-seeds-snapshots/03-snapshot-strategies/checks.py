from dbt_lessons.labkit import check, submit


def snap(t) -> dict:
    node = t.manifest()["nodes"].get("snapshot.shopflow.products_snapshot")
    t.expect(node, "dbt doesn't see a snapshot called products_snapshot.", "Add it to snapshots/_snapshots.yml.")
    return node


@check("products_snapshot snapshots the shop.products source")
def _(t):
    t.expect_equal(snap(t)["depends_on"]["nodes"], ["source.shopflow.shop.products"], "products_snapshot reads")


@check("it uses the check strategy on price_cents and is_active only")
def _(t):
    c = snap(t)["config"]
    t.expect_equal(c.get("strategy"), "check", "strategy (raw.products has no updated-at column)")
    t.expect_equal(c.get("unique_key"), "id", "unique_key")
    cols = c.get("check_cols")
    t.expect(cols != "all", "check_cols: all would version every name or SKU typo fix too.")
    t.expect_equal(sorted(cols or []), ["is_active", "price_cents"], "check_cols")


@check("it records deleted products as a new version")
def _(t):
    t.expect_equal(snap(t)["config"].get("hard_deletes"), "new_record", "hard_deletes")


@check("product_price_history is built on the snapshot")
def _(t):
    deps = t.model("product_price_history")["depends_on"]["nodes"]
    t.expect("snapshot.shopflow.products_snapshot" in deps, "product_price_history doesn't ref('products_snapshot').")
    t.expect("cents_to_currency" in t.model_sql("product_price_history"), "Convert price_cents with cents_to_currency.")


@submit("the first snapshot: 20 products, all current")
def _(t):
    t.dbt("build")
    t.expect_equal(
        t.query("select count(*), count(*) filter (where is_current) from main.product_price_history")[0],
        (20, 20),
        "(rows, current rows) in product_price_history",
    )


@submit("price changes and deactivations are versioned; renames aren't; deletions are recorded")
def _(t):
    t.execute("update raw.products set price_cents = 25900 where id = 1")
    t.execute("update raw.products set is_active = false where id = 2")
    t.execute("update raw.products set name = 'Basecamp 4P Family Tent (2026)' where id = 3")
    t.execute("delete from raw.products where id = 20")
    t.dbt("snapshot", "--select", "products_snapshot")
    t.dbt("run", "--select", "product_price_history")
    versions = dict(t.query("select product_id, count(*) from main.product_price_history group by 1"))
    t.expect_equal(
        {k: versions.get(k) for k in (1, 2, 3, 20)},
        {1: 2, 2: 2, 3: 1, 20: 2},
        "versions per product (1: price change, 2: deactivated, 3: renamed only, 20: deleted)",
    )
    prices = t.query(
        "select price, is_current from main.product_price_history where product_id = 1 order by valid_from"
    )
    t.expect_equal([(float(p), c) for p, c in prices], [(249.0, False), (259.0, True)], "product 1's price history")
    deleted = t.query(
        "select is_deleted, is_current from main.product_price_history where product_id = 20 order by valid_from"
    )
    t.expect_equal(deleted, [(False, False), (True, True)], "product 20's versions (is_deleted, is_current)")
