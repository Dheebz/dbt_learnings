import re

from dbt_lessons.labkit import check, submit

USES = {
    "stg_payments": ("amount_cents", "amount"),
    "stg_order_items": ("unit_price_cents", "unit_price"),
    "stg_products": ("price_cents", "price"),
}


def macro(t) -> dict:
    m = t.manifest()["macros"].get("macro.shopflow.cents_to_currency")
    t.expect(m, "No macro called cents_to_currency.", "Define it in macros/cents_to_currency.sql with {% macro … %}.")
    return m


@check("cents_to_currency is a macro in macros/, with a scale argument defaulting to 2")
def _(t):
    m = macro(t)
    t.expect(m["original_file_path"].startswith("macros/"), f"It's defined in {m['original_file_path']}.")
    sig = re.search(r"macro\s+cents_to_currency\s*\(([^)]*)\)", m["macro_sql"])
    t.expect(sig, "Couldn't read the macro's signature.")
    args = [a.strip().replace(" ", "") for a in sig.group(1).split(",")]
    t.expect_equal(args, ["column_name", "scale=2"], "macro arguments")


@check("it compiles to an exact decimal, never a float")
def _(t):
    rows = t.dbt_show(
        "select cast({{ cents_to_currency('1999') }} as varchar) as a,"
        " cast({{ cents_to_currency('1999', 3) }} as varchar) as b"
    )
    t.expect_equal(
        [str(rows[0]["a"]), str(rows[0]["b"])], ["19.99", "19.990"], "cents_to_currency(1999), with scale 2 and 3"
    )
    sql = t.manifest()["macros"]["macro.shopflow.cents_to_currency"]["macro_sql"].lower()
    t.expect(
        "decimal" in sql or "numeric" in sql,
        "The macro doesn't cast to a decimal.",
        "cast(… as decimal(12, {{ scale }}))",
    )


@check("the three staging models call the macro instead of dividing by hand")
def _(t):
    for model, (cents, _col) in USES.items():
        sql = t.model_sql(model)
        t.expect(
            re.search(r"cents_to_currency\(\s*['\"]" + cents + r"['\"]", sql),
            f"{model} doesn't call cents_to_currency('{cents}').",
        )
        t.expect("/ 100" not in sql and "/100" not in sql, f"{model} still divides by 100 itself.")


@check("the macro is documented, arguments and all")
def _(t):
    m = macro(t)
    t.expect(m["description"].strip(), "cents_to_currency has no description.", "Describe it in macros/_macros.yml.")
    args = [a["name"] for a in m.get("arguments") or []]
    t.expect_equal(args, ["column_name", "scale"], "documented arguments")


@check("dbt accepts the macro docs (argument names and types match)")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    bad = [ln.split("]: ")[-1] for ln in r.out.splitlines() if "for macro" in ln and "yaml" in ln]
    t.expect(
        not bad,
        "\n".join(bad),
        "Argument names must match the macro's signature, in order. Valid types: string, integer, float, "
        "bool, any, relation, column, list[string], dict[string, any], optional[...].",
    )


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")


@submit("money is DECIMAL(12,2) in all three staging models, and the totals are unchanged")
def _(t):
    for model, (cents, col) in USES.items():
        dtype = t.query(
            f"select data_type from information_schema.columns where table_name = '{model}' and column_name = '{col}'"
        )
        t.expect_equal(dtype[0][0] if dtype else None, "DECIMAL(12,2)", f"type of {model}.{col}")
        raw = model.removeprefix("stg_")
        got = t.query(f"select sum({col}) from main.{model}")[0][0]
        want = t.query(f"select sum({cents}) from raw.{raw}")[0][0]
        t.expect_equal(round(float(got) * 100), want, f"sum of {model}.{col} in cents")
