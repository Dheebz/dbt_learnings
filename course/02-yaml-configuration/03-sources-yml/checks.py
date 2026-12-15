import json

from dbt_lessons.labkit import check, submit

DOCUMENTED = {
    "customers": ["id", "first_name", "last_name", "email", "signup_date", "country_code"],
    "orders": ["id", "user_id", "order_date", "status", "_etl_loaded_at"],
    "payments": ["id", "order_id", "payment_method", "status", "amount_cents", "created_at"],
}
PII = {"first_name", "last_name", "email"}


def shop(t) -> dict:
    return {s["name"]: s for s in t.sources().values() if s["source_name"] == "shop"}


@check("the shop source still declares all five tables in schema raw")
def _(t):
    tables = shop(t)
    t.expect_equal(
        sorted(tables), sorted(["customers", "orders", "order_items", "products", "payments"]), "shop tables"
    )
    wrong = {n: s["schema"] for n, s in tables.items() if s["schema"] != "raw"}
    t.expect(not wrong, f"Tables not in schema raw: {wrong}")


@check("every shop table has the tag shop and meta.owner platform-team")
def _(t):
    for name, s in shop(t).items():
        t.expect(
            "shop" in s["tags"],
            f"source shop.{name} doesn't have the tag `shop` (tags: {s['tags']}).",
            'Set it once on the source: `config: {tags: ["shop"]}`. Tables inherit it.',
        )
        t.expect_equal(s["config"]["meta"].get("owner"), "platform-team", f"meta.owner of shop.{name}")


@check("only customers is tagged pii")
def _(t):
    pii = sorted(n for n, s in shop(t).items() if "pii" in s["tags"])
    t.expect_equal(
        pii, ["customers"], "tables tagged pii", 'Put `config: {tags: ["pii"]}` on the customers table only.'
    )


@check("every column of customers, orders and payments is documented")
def _(t):
    tables = shop(t)
    for table, cols in DOCUMENTED.items():
        got = tables[table]["columns"]
        missing = [c for c in cols if not (got.get(c, {}).get("description") or "").strip()]
        t.expect(
            not missing,
            f"shop.{table}: no description for {', '.join(missing)}",
            "Use the RAW column names (see `describe raw.<table>` in mise run lab:sql).",
        )
        extra = sorted(set(got) - set(cols))
        t.expect(
            not extra,
            f"shop.{table} documents columns that aren't in the raw table: {', '.join(extra)}",
            "Staging names (customer_id, amount) don't exist in raw. Use the raw names.",
        )


@check("the personal-data columns are flagged with meta.contains_pii")
def _(t):
    cols = shop(t)["customers"]["columns"]
    for c in sorted(PII):
        meta = (cols.get(c) or {}).get("meta") or {}
        t.expect(
            meta.get("contains_pii") is True,
            f"customers.{c} isn't flagged with meta contains_pii: true.",
            "Under that column: `config: {meta: {contains_pii: true}}` (a boolean, so no quotes).",
        )
    flagged = sorted(c for c, v in cols.items() if (v.get("meta") or {}).get("contains_pii"))
    t.expect_equal(flagged, sorted(PII), "columns flagged contains_pii")


@submit("every documented column exists in the freshly loaded raw tables")
def _(t):
    for table, cols in DOCUMENTED.items():
        real = set(t.columns(f"raw.{table}"))
        t.expect(real, f"raw.{table} has no columns on the fresh warehouse?")
        ghost = [c for c in cols if c not in real]
        t.expect(not ghost, f"Documented but not in raw.{table}: {ghost}")


@submit("tag:pii selects exactly one source table")
def _(t):
    r = t.dbt("ls", "--resource-type", "source", "--select", "tag:pii", "--output", "json", "--quiet")
    got = [json.loads(line)["unique_id"] for line in r.out.splitlines() if line.startswith("{")]
    t.expect_equal(got, ["source.shopflow.shop.customers"], "sources selected by tag:pii")


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")
