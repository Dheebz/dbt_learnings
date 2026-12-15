import re

from dbt_lessons.labkit import check, submit

MODEL = "orders_per_day"


@check("dbt finds the orders_per_day model")
def _(t):
    node = t.model(MODEL)
    t.expect_equal(node["original_file_path"], "models/orders_per_day.sql", "model file")


@check("the model is a single select (no DDL, no trailing semicolon)")
def _(t):
    sql = t.model_sql(MODEL).strip().lower()
    t.expect(sql, "The model is empty.")
    t.expect(
        not re.search(r"\bcreate\s+(or\s+replace\s+)?(table|view)\b", sql),
        "The model contains CREATE TABLE/VIEW. dbt writes the DDL for you.",
        "Keep only the select.",
    )
    t.expect(not sql.endswith(";"), "The model ends with a semicolon.", "Delete the trailing `;`.")
    t.expect(sql.startswith(("select", "with")), "A model should start with `select` (or a `with` CTE).")


@check("you've run it: main.orders_per_day exists in your warehouse")
def _(t):
    kind = t.relation_type("main", MODEL)
    t.expect(
        kind is not None,
        "There's no orders_per_day in your warehouse yet.",
        "From workspace/shopflow run: dbt run --select orders_per_day",
    )
    t.expect_equal(kind, "VIEW", "relation type", "The project default is a view. Did you override it?")


@submit("dbt run --select orders_per_day succeeds on a fresh warehouse")
def _(t):
    t.dbt("run", "--select", MODEL)


@submit("it has the columns order_date, number_of_orders")
def _(t):
    t.expect_equal(
        t.model_columns(MODEL),
        ["order_date", "number_of_orders"],
        "columns",
        "Alias the count: count(*) as number_of_orders",
    )


@submit("one row per day, with the right counts")
def _(t):
    got = t.query(f"select order_date, number_of_orders from main.{MODEL} order by order_date")
    want = t.query("select order_date, count(*) from raw.orders group by 1 order by 1")
    t.expect(
        len(got) == len(want),
        f"Expected {len(want)} days, got {len(got)} rows.",
        "Group by order_date so each day is one row.",
    )
    t.expect(got == want, "Some daily counts are wrong.", "count(*) per order_date, from raw.orders.")
