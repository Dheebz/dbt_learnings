import json

from dbt_lessons.labkit import check, submit

WINDOW = {"warn_after": {"count": 12, "period": "hour"}, "error_after": {"count": 24, "period": "hour"}}


def source(t, table: str) -> dict:
    s = t.sources().get(f"shop.{table}")
    t.expect(s, f"dbt doesn't see the source table shop.{table}.")
    return s


def freshness(t) -> dict[str, str]:
    """Run `dbt source freshness` and return {table: status} from sources.json."""
    t.dbt("source", "freshness", expect_ok=False)
    out = t.scratch / "target" / "sources.json"
    t.expect(out.exists(), "`dbt source freshness` didn't write target/sources.json.")
    results = json.loads(out.read_text())["results"]
    return {r["unique_id"].rsplit(".", 1)[-1]: r["status"] for r in results}


@check("orders and payments say which column records when they were loaded")
def _(t):
    t.expect_equal(source(t, "orders")["loaded_at_field"], "_etl_loaded_at", "shop.orders loaded_at_field")
    t.expect_equal(source(t, "payments")["loaded_at_field"], "created_at", "shop.payments loaded_at_field")


@check("both warn after 12 hours and error after 24")
def _(t):
    for table in ("orders", "payments"):
        f = source(t, table)["freshness"] or {}
        t.expect_equal(
            {k: f.get(k) for k in WINDOW},
            WINDOW,
            f"shop.{table} freshness",
            "Set it once for the whole source, under the source's config:, and let the tables inherit it.",
        )


@check("tables with no load timestamp opt out of freshness")
def _(t):
    for table in ("customers", "order_items", "products"):
        f = source(t, table)["freshness"]
        t.expect(
            not f or not any((f.get(k) or {}).get("count") for k in WINDOW),
            f"shop.{table} has a freshness rule but no loaded_at_field, so `dbt source freshness` "
            "fails on it (DuckDB can't check freshness from table metadata).",
            f"Give shop.{table} `config: {{freshness: null}}`.",
        )


@submit("the lab's data, loaded long ago, is stale: both sources error")
def _(t):
    t.expect_equal(
        freshness(t),
        {"orders": "error", "payments": "error"},
        "freshness results (only orders and payments should be checked)",
    )


def load_at(t, table: str, column: str, hours_ago: int) -> None:
    """Shift a table's timestamps so its newest row is `hours_ago` hours old."""
    t.execute(
        f"update raw.{table} set {column} = {column} + ("
        f"now() at time zone 'UTC' - interval {hours_ago} hour - (select max({column}) from raw.{table}))"
    )


@submit("after a fresh load: orders 2h old pass, payments 18h old warn")
def _(t):
    load_at(t, "orders", "_etl_loaded_at", 2)
    load_at(t, "payments", "created_at", 18)
    t.expect_equal(freshness(t), {"orders": "pass", "payments": "warn"}, "freshness results")


@submit("and when the loader stalls for 30 hours, orders error")
def _(t):
    load_at(t, "orders", "_etl_loaded_at", 30)
    t.expect_equal(freshness(t)["orders"], "error", "shop.orders freshness")
