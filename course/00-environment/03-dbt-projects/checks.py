from dbt_lessons.labkit import check

STANDARD_DIRS = ["models", "seeds", "snapshots", "tests", "macros", "analyses"]


@check("workspace/shopflow/dbt_project.yml exists and is valid YAML")
def _(t):
    t.path("dbt_project.yml", fix="From workspace/, run: dbt init shopflow --skip-profile-setup")
    t.data["proj"] = t.yaml("dbt_project.yml")


@check("the project is named shopflow and uses the shopflow profile")
def _(t):
    p = t.data["proj"]
    t.expect_equal(p.get("name"), "shopflow", "name:", "Keep the name dbt init generated.")
    t.expect_equal(
        p.get("profile"), "shopflow", "profile:", "The profile name must be shopflow (lesson 0.7 defines it)."
    )


@check("the standard project folders exist")
def _(t):
    missing = [d for d in STANDARD_DIRS if not (t.project / d).is_dir()]
    t.expect(
        not missing,
        f"Missing folders: {', '.join(missing)}",
        "Don't delete the scaffolded folders, only models/example/. Recreate them with mkdir.",
    )


@check("the example models are deleted")
def _(t):
    t.expect(
        not (t.project / "models" / "example").exists(),
        "models/example/ still exists.",
        "rm -rf workspace/shopflow/models/example",
    )
    leftovers = [p.name for p in (t.project / "models").rglob("my_*_dbt_model.sql")]
    t.expect(not leftovers, f"Example models still around: {', '.join(leftovers)}")


@check("dbt_project.yml has no config for the example folder")
def _(t):
    models = t.data["proj"].get("models") or {}
    t.expect(
        isinstance(models, dict) and "shopflow" in models,
        "The `models:` block should configure your project: `models:` → `shopflow:`.",
        "Indent `shopflow:` two spaces under `models:`.",
    )
    cfg = models["shopflow"] or {}
    t.expect(
        "example" not in cfg,
        "`models: shopflow: example:` still configures a folder that no longer exists. "
        "dbt would warn about an unused configuration path.",
        "Delete the `example:` block.",
    )


@check("the project defaults models to views")
def _(t):
    cfg = t.data["proj"]["models"]["shopflow"] or {}
    t.expect_equal(
        cfg.get("+materialized"),
        "view",
        "models.shopflow.+materialized",
        "Add `+materialized: view` under `shopflow:` (the + matters).",
    )


@check("target/ and dbt_packages/ are git-ignored")
def _(t):
    ignored = t.read(".gitignore").split()
    for d in ("target/", "dbt_packages/"):
        t.expect(
            d in ignored or d.rstrip("/") in ignored,
            f".gitignore doesn't ignore {d}",
            "dbt init generates this .gitignore. Restore it: target/, dbt_packages/, logs/",
        )
