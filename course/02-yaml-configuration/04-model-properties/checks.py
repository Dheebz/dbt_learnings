import json

from dbt_lessons.labkit import check, submit

FILES = {
    "models/staging/_staging__models.yml": [
        "stg_customers",
        "stg_orders",
        "stg_payments",
        "stg_products",
        "stg_order_items",
    ],
    "models/marts/_marts__models.yml": ["customer_orders", "orders_per_day", "revenue_by_status"],
}


@check("both properties files exist and are valid YAML with a models: list")
def _(t):
    for rel in FILES:
        data = t.yaml(rel)
        t.expect(
            isinstance(data, dict) and isinstance(data.get("models"), list),
            f"{rel} should have a top-level `models:` key holding a list (items start with `- name:`).",
        )


@check("dbt parses with no properties for models that don't exist")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    ghosts = [ln for ln in r.out.splitlines() if "Did not find matching node" in ln]
    t.expect(
        not ghosts,
        "Properties for a model that doesn't exist (typo?):\n" + "\n".join(g.split("]: ")[-1] for g in ghosts),
        "The `name:` must match the .sql file name exactly.",
    )


@check("every model is described, from its own folder's properties file")
def _(t):
    models = t.models()
    for rel, names in FILES.items():
        for name in names:
            m = models[name]
            got = (m.get("patch_path") or "").split("://")[-1]
            t.expect(
                got == rel,
                f"{name}'s properties come from {got or 'nowhere'}, expected {rel}.",
                f"Add `- name: {name}` to {rel} (one properties file per folder).",
            )
            t.expect(len(m["description"].strip()) >= 10, f"{name} has no real description.")


@check("revenue_by_status: tagged finance (as well as marts), owned by finance-analytics")
def _(t):
    m = t.model("revenue_by_status")
    t.expect(
        "finance" in m["tags"],
        f"revenue_by_status has tags {m['tags']}, without finance.",
        "Put tags under `config:` in the properties entry. A top-level `tags:` is silently ignored.",
    )
    t.expect_equal(sorted(m["tags"]), ["finance", "marts"], "revenue_by_status tags (folder tag + its own)")
    t.expect_equal(m["config"]["meta"].get("owner"), "finance-analytics", "revenue_by_status meta.owner")


@check("every other model still belongs to analytics")
def _(t):
    wrong = {n: m["config"]["meta"].get("owner") for n, m in t.models().items() if n != "revenue_by_status"}
    wrong = {n: o for n, o in wrong.items() if o != "analytics"}
    t.expect(not wrong, f"Owner changed on models it shouldn't have: {wrong}")


@submit("tag:finance selects only revenue_by_status")
def _(t):
    r = t.dbt("ls", "--select", "tag:finance", "--output", "json", "--quiet")
    got = [json.loads(line)["name"] for line in r.out.splitlines() if line.startswith("{")]
    t.expect_equal(got, ["revenue_by_status"], "selected by tag:finance")


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")
