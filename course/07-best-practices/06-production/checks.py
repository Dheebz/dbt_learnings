from dbt_lessons.labkit import check, submit


def outputs(t) -> dict:
    profile = (t.yaml("profiles.yml") or {}).get("shopflow") or {}
    return profile.get("outputs") or {}


def prod_job(t) -> list[str]:
    task = (t.toml("mise.toml").get("tasks") or {}).get("prod")
    t.expect(task, "mise.toml has no [tasks.prod].", "Add the production job as a mise task.")
    run = task.get("run")
    return [run] if isinstance(run, str) else list(run or [])


@check("profiles.yml has a prod target in its own schema, and dev is still the default")
def _(t):
    profile = (t.yaml("profiles.yml") or {}).get("shopflow") or {}
    t.expect_equal(profile.get("target"), "dev", "the default target", "Never make production the default.")
    outs = outputs(t)
    t.expect("prod" in outs, "profiles.yml has no prod output.")
    prod, dev = outs["prod"], outs.get("dev") or {}
    t.expect_equal(prod.get("type"), "duckdb", "prod's type")
    t.expect_equal(prod.get("schema"), "prod", "prod's schema")
    t.expect(
        (dev.get("schema") or "main") != "prod",
        "dev and prod write to the same schema: a dev build would overwrite production.",
    )


@check("dbt can connect with --target prod")
def _(t):
    t.dbt("debug", "--target", "prod", what="dbt debug --target prod")


@check("the prod task checks freshness, then builds and tests, then saves the artifacts")
def _(t):
    steps = prod_job(t)
    text = "\n".join(steps)

    def first(word: str) -> int:
        hits = [i for i, s in enumerate(steps) if word in s]
        t.expect(hits, f"The prod task never runs `{word}`.")
        return hits[0]

    fresh, build = first("source freshness"), first("dbt build")
    t.expect(fresh < build, "The prod task builds before it checks freshness: stale data would be published.")
    for step in (steps[fresh], steps[build]):
        t.expect("--target prod" in step, f"`{step}` doesn't use --target prod.")
    t.expect("manifest.json" in text, "The prod task doesn't save target/manifest.json (lesson 7.5's --state).")


@submit("after a fresh load, the prod job runs end to end")
def _(t):
    for table, column in (("orders", "_etl_loaded_at"), ("payments", "created_at")):
        t.execute(
            f"update raw.{table} set {column} = {column} + ("
            f"now() at time zone 'UTC' - interval 1 hour - (select max({column}) from raw.{table}))"
        )
    for step in prod_job(t):
        r = t.run(step)
        t.expect(r.ok, f"`{step}` failed:\n{r.out[-3000:]}")


@submit("production lives in the prod schema, separate from dev")
def _(t):
    for name in ("customer_orders", "int_orders", "successful_payments", "customer_segments"):
        t.expect(t.relation_type("prod", name), f"prod.{name} doesn't exist after the prod job.")
        t.expect(not t.relation_type("main", name), f"The prod job built main.{name}: that's dev's schema.")
    t.expect(t.exists("prod_artifacts/manifest.json"), "The prod job didn't save prod_artifacts/manifest.json.")
