import yaml

from dbt_lessons.labkit import check, submit

SEGMENTS = """
    select
        case
            when lifetime_value >= {threshold} then 'vip'
            when number_of_orders = 0 then 'no_orders'
            else 'regular'
        end as segment,
        count(*)
    from main.customer_orders
    group by 1
"""


@check("customer_segments is a Python model built from customer_orders")
def _(t):
    node = t.model("customer_segments")
    t.expect_equal(node["language"], "python", "customer_segments' language", "Write it as customer_segments.py.")
    t.expect_equal(t.depends_on("customer_segments"), {"model.customer_orders"}, "customer_segments' parents")


@check("the VIP threshold is configuration, set in YAML and read with dbt.config.get")
def _(t):
    node = t.model("customer_segments")
    t.expect_equal(node["config"].get("vip_threshold"), 500, "customer_segments' vip_threshold config")
    t.expect(
        (node.get("patch_path") or "").endswith("_marts__models.yml"),
        "customer_segments isn't described in models/marts/_marts__models.yml.",
    )
    code = node["raw_code"]
    t.expect(
        'dbt.config.get("vip_threshold")' in code or "dbt.config.get('vip_threshold')" in code,
        'customer_segments.py doesn\'t read dbt.config.get("vip_threshold").',
    )
    t.expect("500" not in code, "customer_segments.py still has 500 in it: read the threshold from config instead.")


@check("customer_segments is documented and tested")
def _(t):
    t.expect(t.model("customer_segments")["description"].strip(), "customer_segments has no description.")
    for kind, column in (("unique", "customer_id"), ("not_null", "customer_id"), ("accepted_values", "segment")):
        t.expect(
            t.find_tests(kind, model="customer_segments", column=column),
            f"customer_segments.{column} has no {kind} test.",
        )


@submit("it builds and passes its tests, and the segments are right")
def _(t):
    t.dbt(
        "build", "--select", "+customer_segments", "--indirect-selection", "cautious", what="building customer_segments"
    )
    got = dict(t.query("select segment, count(*) from main.customer_segments group by 1"))
    t.expect_equal(got, dict(t.query(SEGMENTS.format(threshold=500))), "customers per segment (threshold 500)")
    t.data["patch"] = t.model("customer_segments")["patch_path"].split("://", 1)[1]


@submit("raising vip_threshold to 1000 in YAML changes the segments, with no code change")
def _(t):
    path = t.path(t.data["patch"])
    doc = yaml.safe_load(path.read_text())
    for m in doc["models"]:
        if m.get("name") == "customer_segments":
            m.setdefault("config", {})["vip_threshold"] = 1000
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    t.dbt("build", "--select", "customer_segments", what="rebuilding with vip_threshold: 1000")
    got = dict(t.query("select segment, count(*) from main.customer_segments group by 1"))
    t.expect_equal(got, dict(t.query(SEGMENTS.format(threshold=1000))), "customers per segment (threshold 1000)")
