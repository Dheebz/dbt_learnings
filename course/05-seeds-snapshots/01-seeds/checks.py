from dbt_lessons.labkit import check, submit


def seed(t) -> dict:
    seeds = {n["name"]: n for n in t.manifest()["nodes"].values() if n["resource_type"] == "seed"}
    t.expect("countries" in seeds, "dbt doesn't see a seed called countries.", "It lives at seeds/countries.csv.")
    return seeds["countries"]


@check("the countries seed has explicit column types for its two traps")
def _(t):
    types = {k: "".join(str(v).lower().split()) for k, v in (seed(t)["config"].get("column_types") or {}).items()}
    t.expect(
        types.get("iso_numeric") in {"varchar", "text", "string"},
        f"iso_numeric's column type is {types.get('iso_numeric')!r}: inferred as a number, Austria's 040 becomes 40.",
        "In seeds/_seeds.yml: config: {column_types: {iso_numeric: varchar, …}}",
    )
    t.expect_equal(types.get("vat_rate"), "decimal(4,3)", "column type of vat_rate")


@check("the seed is documented and its key is tested")
def _(t):
    s = seed(t)
    t.expect(s["description"].strip(), "The countries seed has no description.")
    for kind in ("unique", "not_null"):
        hits = [
            x
            for x in t.data_tests()
            if x["type"] == kind
            and x["column"] == "country_code"
            and "seed.shopflow.countries" in t.manifest()["nodes"][x["id"]]["depends_on"]["nodes"]
        ]
        t.expect(hits, f"No {kind} test on countries.country_code.")


@check("every customer's country must exist in the seed (relationships)")
def _(t):
    tests = t.find_tests("relationships", "stg_customers", "country_code")
    t.expect(tests, "No relationships test from stg_customers.country_code to the seed.")
    to = str(tests[0]["kwargs"].get("to", "")).replace('"', "'").replace(" ", "")
    t.expect_equal(to, "ref('countries')", "relationships target")


@check("revenue_by_country reads the seed with ref()")
def _(t):
    deps = set(t.model("revenue_by_country")["depends_on"]["nodes"])
    t.expect("seed.shopflow.countries" in deps, "revenue_by_country doesn't ref('countries').")
    for kind in ("unique", "not_null"):
        t.expect(
            t.find_tests(kind, "revenue_by_country", "country_code"), f"No {kind} on revenue_by_country.country_code."
        )


@submit("dbt build loads the seed and builds everything on a fresh warehouse")
def _(t):
    r = t.dbt("build")
    t.expect("ERROR=0" in r.out and "WARN=0" in r.out, "dbt build reported errors or warnings.")


@submit("the seed's types survived loading: Austria is 040, VAT is a decimal")
def _(t):
    t.expect_equal(
        t.query("select iso_numeric from main.countries where country_code = 'AT'")[0][0], "040", "AT iso_numeric"
    )
    dtype = t.query(
        "select data_type from information_schema.columns where table_name = 'countries' and column_name = 'vat_rate'"
    )
    t.expect_equal(dtype[0][0], "DECIMAL(4,3)", "type of countries.vat_rate")


@submit("revenue_by_country covers every country, and the money adds up")
def _(t):
    rows = dict(t.query("select country_code, customers from main.revenue_by_country"))
    t.expect_equal(len(rows), 10, "countries in revenue_by_country")
    t.expect_equal((rows.get("NO"), rows.get("AT")), (0, 0), "customers in Norway and Austria (launching soon)")
    got = t.query("select sum(revenue) from main.revenue_by_country")[0][0]
    want = t.query("select sum(lifetime_value) from main.customer_orders")[0][0]
    t.expect(abs(float(got) - float(want)) < 0.01, f"sum(revenue) is {got}, expected {want}.")
    gb = t.query("select revenue, revenue_ex_vat from main.revenue_by_country where country_code = 'GB'")[0]
    t.expect(abs(float(gb[1]) - float(gb[0]) / 1.2) < 0.01, f"GB revenue_ex_vat is {gb[1]}, expected revenue / 1.20.")


@submit("a customer from a country that isn't in the seed is caught")
def _(t):
    t.execute("insert into raw.customers values (9001, 'New', 'Market', 'x@example.com', '2025-12-01', 'XX')")
    outcomes = t.test_outcomes("test", "--select", "stg_customers")
    test = t.find_tests("relationships", "stg_customers", "country_code")[0]
    t.expect_equal(outcomes.get(test["id"], {}).get("status"), "fail", "relationships(country_code → countries) status")
