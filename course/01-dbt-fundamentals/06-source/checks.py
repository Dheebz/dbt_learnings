from collections import defaultdict

from dbt_lessons.labkit import check, submit

TABLES = ["customers", "orders", "order_items", "products", "payments"]


@check("stg_products and stg_order_items exist in models/staging/")
def _(t):
    for m in ("stg_products", "stg_order_items"):
        t.expect_equal(t.model(m)["original_file_path"], f"models/staging/{m}.sql", f"location of {m}")


@check("every source table has exactly one staging model")
def _(t):
    users = defaultdict(list)
    for name in t.models():
        for dep in t.depends_on(name):
            if dep.startswith("source.shop."):
                users[dep.removeprefix("source.shop.")].append(name)
    for table in TABLES:
        t.expect(users[table], f"source('shop', '{table}') has no staging model.", f"Create stg_{table}.sql")
        t.expect(
            len(users[table]) == 1,
            f"source('shop', '{table}') is used by {', '.join(users[table])}: "
            "there should be exactly one staging model per source table.",
        )


@check("only staging models call source()")
def _(t):
    offenders = [
        n for n in t.models() if not n.startswith("stg_") and any(d.startswith("source.") for d in t.depends_on(n))
    ]
    t.expect(
        not offenders,
        f"Non-staging models read sources directly: {', '.join(offenders)}",
        "ref() the staging model instead.",
    )


@check("each new staging model depends only on its own source")
def _(t):
    t.expect_equal(t.depends_on("stg_products"), {"source.shop.products"}, "stg_products dependencies")
    t.expect_equal(t.depends_on("stg_order_items"), {"source.shop.order_items"}, "stg_order_items dependencies")


@submit("the staging layer builds on a fresh warehouse")
def _(t):
    r = t.dbt("run", "--select", "staging")
    t.expect("PASS=5" in r.out, "Expected 5 staging models to build.")


@submit("stg_products: the right columns, price in dollars, 20 products")
def _(t):
    t.expect_equal(
        t.model_columns("stg_products"),
        ["product_id", "sku", "product_name", "category", "price", "is_active"],
        "columns",
    )
    n, total = t.query("select count(*), round(sum(price), 2) from main.stg_products")[0]
    t.expect_equal(n, 20, "row count")
    want = t.query("select round(sum(price_cents) / 100.0, 2) from raw.products")[0][0]
    t.expect(float(total) == float(want), f"Prices sum to {total}, expected {want}: are they in dollars?")


@submit("stg_order_items: the right columns, unit_price in dollars, every line kept")
def _(t):
    t.expect_equal(
        t.model_columns("stg_order_items"),
        ["order_item_id", "order_id", "product_id", "quantity", "unit_price"],
        "columns",
    )
    n, total = t.query("select count(*), round(sum(unit_price * quantity), 2) from main.stg_order_items")[0]
    want_n, want = t.query("select count(*), round(sum(unit_price_cents * quantity) / 100.0, 2) from raw.order_items")[
        0
    ]
    t.expect_equal(n, want_n, "row count")
    t.expect(float(total) == float(want), f"Line totals sum to {total}, expected {want}: is unit_price in dollars?")
