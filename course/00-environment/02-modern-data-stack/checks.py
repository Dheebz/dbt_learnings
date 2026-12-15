from dbt_lessons.labkit import check, submit

QUERY = "explore/dirty_emails.sql"


@check("explore/dirty_emails.sql exists and reads raw.customers")
def _(t):
    sql = t.sql(QUERY, base="workspace").lower()
    t.expect("raw.customers" in sql, "Your query doesn't read from raw.customers.")
    t.expect(
        "where" in sql,
        "Without a `where` clause you'll return every customer, not just the dirty ones.",
        "Filter rows whose email differs from its clean form.",
    )


@submit("your query runs on a fresh warehouse with the right columns")
def _(t):
    sql = t.sql(QUERY, base="workspace").strip().rstrip(";")
    try:
        cols = [r[0] for r in t.query(f"describe select * from ({sql})")]
        t.data["rows"] = t.query(f"select * from ({sql})")
    except Exception as e:
        t.fail(f"DuckDB couldn't run your query:\n{e}", "Run it in `mise run lab:sql` to see the error.")
    t.expect_equal(cols, ["customer_id", "raw_email", "clean_email"], "Column names (in order)")


@submit("it finds exactly the customers with dirty emails")
def _(t):
    want = t.query("select id from raw.customers where email <> lower(trim(email)) order by id")
    got_ids = [r[0] for r in t.data["rows"]]
    want_ids = [r[0] for r in want]
    missing, extra = set(want_ids) - set(got_ids), set(got_ids) - set(want_ids)
    t.expect(
        not missing,
        f"{len(missing)} dirty customers are missing, e.g. ids {sorted(missing)[:5]}",
        "Emails with stray spaces count too: compare against lower(trim(email)).",
    )
    t.expect(not extra, f"{len(extra)} customers are already clean but were returned, e.g. ids {sorted(extra)[:5]}")
    t.expect(got_ids == want_ids, "The rows aren't ordered by customer_id.", "Add: order by customer_id")


@submit("clean_email is lowercased and trimmed")
def _(t):
    bad = [r for r in t.data["rows"] if r[2] != r[1].strip().lower()]
    t.expect(
        not bad,
        f"clean_email is wrong for {len(bad)} rows, e.g. {bad[0][1]!r} → {bad[0][2]!r}" if bad else "",
        "Use lower(trim(email)).",
    )
