from dbt_lessons.labkit import check, submit

MODEL = "stg_customers"
COLUMNS = ["customer_id", "first_name", "last_name", "email", "signed_up_on", "country_code"]


@check("model file exists at models/staging/stg_customers.sql")
def _(t):
    t.path("models/staging/stg_customers.sql")
    t.expect_equal(t.model(MODEL)["original_file_path"], "models/staging/stg_customers.sql", "model file")


@check("it references source('shop', 'customers') and nothing else")
def _(t):
    t.expect_equal(
        t.depends_on(MODEL),
        {"source.shop.customers"},
        "the model's dependencies",
        "Select from {{ source('shop', 'customers') }}: one staging model, one source.",
    )
    t.expect(
        "raw." not in t.model_sql(MODEL).lower(), "The model still hard-codes a raw.* table.", "Use source() instead."
    )


@check("email is lowercased and trimmed")
def _(t):
    sql = t.model_sql(MODEL).lower().replace(" ", "")
    t.expect("lower(" in sql and "trim(" in sql, "The email column isn't normalised: it needs both lower() and trim().")


@check("no filters, joins or aggregations (it's staging)")
def _(t):
    sql = " ".join(t.model_sql(MODEL).lower().split())
    for kw, why in ((" where ", "filters rows"), (" join ", "joins"), ("group by", "aggregates")):
        t.expect(kw not in sql, f"stg_customers {why}. Staging models keep every raw row, 1:1.")


@submit("dbt successfully executes the model")
def _(t):
    t.dbt("run", "--select", MODEL)


@submit("it outputs exactly the staged columns, in order")
def _(t):
    t.expect_equal(t.model_columns(MODEL), COLUMNS, "columns of stg_customers")


@submit("every email is lowercase and trimmed; every customer is kept")
def _(t):
    n, dirty = t.query(f"select count(*), count(*) filter (where email <> lower(trim(email))) from main.{MODEL}")[0]
    t.expect_equal(n, 120, "row count", "Don't filter: staging keeps every raw customer.")
    t.expect(dirty == 0, f"{dirty} emails still have capitals or stray spaces.", "lower(trim(email)) as email")


@submit("signed_up_on is a DATE")
def _(t):
    kind = t.query(
        f"select data_type from information_schema.columns where table_name = '{MODEL}' "
        "and column_name = 'signed_up_on'"
    )
    t.expect_equal(
        kind[0][0] if kind else None, "DATE", "type of signed_up_on", "cast(signup_date as date) as signed_up_on"
    )
