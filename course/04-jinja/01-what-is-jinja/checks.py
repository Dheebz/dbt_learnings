import re

from dbt_lessons.labkit import check, submit

FILE = "analyses/jinja_basics.sql"
EXPECTED = {
    "shop": "SHOPFLOW",
    "number_of_statuses": 6,
    "all_statuses": "placed, shipped, completed, returned, cancelled, refunded",
    "price_with_vat": 120.0,
    "target_name": "dev",
    "number_of_orders": 400,
}


def compiled(t) -> str:
    t.dbt("compile", "--select", "jinja_basics", "--quiet", what="compiling jinja_basics")
    path = t.scratch / "target" / "compiled" / "shopflow" / FILE
    t.expect(
        path.exists(), f"dbt didn't compile {FILE}.", "Is it in analyses/? Is the file name exactly jinja_basics.sql?"
    )
    return path.read_text()


@check("jinja_basics is an analysis that dbt compiles")
def _(t):
    raw = t.read(FILE)
    t.expect("TODO" not in raw.split("#}", 1)[-1], "There are TODOs left in the SQL.")
    t.data["compiled"] = compiled(t)


@check("Jinja does the work: filters, a computed number, target and ref")
def _(t):
    body = t.read(FILE).split("#}", 1)[-1]
    for pattern, why in [
        (r"\|\s*upper", "upper-case shop_name with the `upper` filter"),
        (r"\|\s*length", "count the statuses with the `length` filter"),
        (r"\|\s*join", "build all_statuses with the `join` filter"),
        (r"vat_rate\s*\)?\s*\}\}", "compute price_with_vat from vat_rate in Jinja"),
        (r"target\.name", "read the target's name from `target`"),
        (r"ref\(\s*['\"]stg_orders['\"]\s*\)", "count stg_orders through ref()"),
    ]:
        t.expect(re.search(pattern, body), f"Expected Jinja to {why}.")
    c = t.data["compiled"]
    t.expect("{{" not in c and "{%" not in c, "The compiled SQL still contains Jinja.")
    t.expect("120.0" in c, "price_with_vat should be computed by Jinja: the compiled SQL should say 120.0.")


@submit("the compiled SQL returns exactly the expected row")
def _(t):
    t.dbt("build")
    sql = compiled(t).strip().rstrip(";")
    try:
        cols = [r[0] for r in t.query(f"describe select * from ({sql})")]
        row = t.query(f"select * from ({sql})")
    except Exception as e:
        t.fail(f"DuckDB couldn't run the compiled SQL:\n{e}")
    t.expect_equal(cols, list(EXPECTED), "columns")
    t.expect_equal(len(row), 1, "rows")
    got = dict(zip(cols, row[0], strict=True))
    got["price_with_vat"] = float(got["price_with_vat"])
    t.expect_equal(got, EXPECTED, "the row")
