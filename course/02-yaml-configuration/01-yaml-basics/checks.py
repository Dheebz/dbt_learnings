from dbt_lessons.labkit import check, submit

FILE = "explore/warehouse.yml"
TABLES = {"customers": 120, "orders": 400, "order_items": 750, "products": 20, "payments": 398}


def doc(t) -> dict:
    data = t.yaml(FILE, base="workspace")
    t.expect(isinstance(data, dict), "The top level of the file should be a mapping (key: value lines).")
    return data


@check("explore/warehouse.yml is valid YAML with a mapping at the top")
def _(t):
    t.data["doc"] = doc(t)


@check("plain strings: project, adapter and the schemas list")
def _(t):
    d = t.data["doc"]
    t.expect_equal(d.get("project"), "shopflow", "project")
    t.expect_equal(d.get("adapter"), "duckdb", "adapter")
    t.expect_equal(d.get("schemas"), ["raw", "main"], "schemas")


@check("dbt_version is the string '1.10', not a number")
def _(t):
    v = t.data["doc"].get("dbt_version")
    t.expect(
        not isinstance(v, float),
        f"dbt_version parsed as the number {v!r}: the trailing zero is gone.",
        'Quote it: dbt_version: "1.10"',
    )
    t.expect_equal(v, "1.10", "dbt_version")


@check("load_time is the string '10:30'")
def _(t):
    v = t.data["doc"].get("load_time")
    t.expect(
        not isinstance(v, int),
        f"load_time parsed as the integer {v!r}: YAML 1.1 reads 10:30 as base-60 (10*60 + 30).",
        'Quote it: load_time: "10:30"',
    )
    t.expect_equal(v, "10:30", "load_time")


@check("countries are four strings, Norway included")
def _(t):
    v = t.data["doc"].get("countries")
    t.expect(isinstance(v, list), f"countries should be a list, got {type(v).__name__}.")
    t.expect(
        False not in v,
        f"countries parsed as {v!r}: an unquoted NO is the boolean false (the 'Norway problem').",
        'Quote it: - "NO"',
    )
    t.expect_equal(v, ["GB", "US", "DE", "NO"], "countries")


@check("tables is a list of five mappings with name, rows and primary_key")
def _(t):
    v = t.data["doc"].get("tables")
    t.expect(isinstance(v, list), "tables should be a list (each item starts with `- `).")
    for item in v:
        t.expect(
            isinstance(item, dict) and {"name", "rows", "primary_key"} <= set(item),
            f"This table entry isn't a mapping with name, rows and primary_key: {item!r}",
            "Line the keys of one item up under each other, below the `- `.",
        )
    got = {i["name"]: i["rows"] for i in v}
    t.expect_equal(got, TABLES, "table names and row counts")
    bad = [i["name"] for i in v if not isinstance(i["rows"], int) or i["primary_key"] != "id"]
    t.expect(not bad, f"rows must be integers and primary_key must be id, check: {', '.join(bad)}")


@check("notes is a multi-line string that keeps its line breaks")
def _(t):
    v = t.data["doc"].get("notes")
    t.expect(isinstance(v, str), "There's no `notes:` string.", "Use a literal block: notes: |")
    lines = [line for line in v.splitlines() if line.strip()]
    t.expect(
        len(lines) >= 2,
        "notes has fewer than two lines: the line breaks were folded away (or there's only one).",
        "Use `|` (literal) rather than `>` (folded), with at least two indented lines.",
    )


@submit("your dbt project still parses and builds on a fresh warehouse")
def _(t):
    t.dbt("build")
