import json

from dbt_lessons.labkit import check, submit

LAYERS = {
    "staging": {"stg_customers", "stg_orders", "stg_payments", "stg_products", "stg_order_items"},
    "marts": {"customer_orders", "orders_per_day", "revenue_by_status"},
}


def as_list(v) -> list:
    return [v] if isinstance(v, str) else list(v or [])


@check("require-dbt-version allows 1.12 and refuses 2.x")
def _(t):
    proj = t.yaml("dbt_project.yml")
    t.expect(
        "require_dbt_version" not in proj,
        "`require_dbt_version` uses underscores. Project-level keys are kebab-case.",
        "Write require-dbt-version:",
    )
    req = as_list(proj.get("require-dbt-version"))
    t.expect(req, "No require-dbt-version in dbt_project.yml.", 'Add: require-dbt-version: [">=1.12.0", "<2.0.0"]')
    spec = " ".join(req).replace(" ", "")
    t.expect(">=1.12" in spec, f"require-dbt-version {req} doesn't set a lower bound of >=1.12.0.")
    t.expect("<2" in spec, f"require-dbt-version {req} doesn't refuse dbt 2.x (an upper bound like <2.0.0).")


@check("flags turns off anonymous usage stats")
def _(t):
    flags = t.yaml("dbt_project.yml").get("flags")
    t.expect(isinstance(flags, dict), "No `flags:` mapping at the top level of dbt_project.yml.")
    t.expect_equal(flags.get("send_anonymous_usage_stats"), False, "flags.send_anonymous_usage_stats")


@check("dbt parses with no unused configuration paths")
def _(t):
    r = t.dbt("parse", "--no-partial-parse", what="dbt couldn't read your project")
    if "unused configuration paths" in r.out:
        paths = [ln.strip("- ").strip() for ln in r.out.splitlines() if ln.strip().startswith("- models.")]
        t.fail(
            f"dbt found config for folders that don't exist: {', '.join(paths) or '(see dbt parse)'}",
            "Folder keys under `shopflow:` must match the folder names in models/ exactly (and configs need a +).",
        )


@check("every model's meta.owner is analytics")
def _(t):
    wrong = {n: m["config"]["meta"].get("owner") for n, m in t.models().items()}
    wrong = {n: o for n, o in wrong.items() if o != "analytics"}
    t.expect(
        not wrong,
        f"These models don't resolve owner = analytics: {wrong}",
        "Set it once for the whole project: `+meta: {owner: analytics}` directly under `shopflow:`.",
    )


@check("each model carries its layer's tag, and only that one")
def _(t):
    models = t.models()
    for layer, names in LAYERS.items():
        for name in sorted(names):
            t.expect(name in models, f"Model {name} is missing.")
            tags = models[name]["tags"]
            t.expect(
                tags == [layer],
                f"{name} has tags {tags}, expected ['{layer}'].",
                f'Add `+tags: ["{layer}"]` under the `{layer}:` folder (with the +).',
            )


@submit("dbt ls --select tag:marts selects exactly the marts")
def _(t):
    r = t.dbt("ls", "--select", "tag:marts", "--output", "json", "--quiet")
    got = {json.loads(line)["name"] for line in r.out.splitlines() if line.startswith("{")}
    t.expect_equal(got, LAYERS["marts"], "models selected by tag:marts")


@submit("the project builds on a fresh warehouse")
def _(t):
    t.dbt("build")
