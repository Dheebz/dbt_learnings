import shutil

from dbt_lessons.labkit import check, submit


def selectors(t) -> dict:
    data = t.yaml("selectors.yml") or {}
    return {s.get("name"): s for s in data.get("selectors") or [] if isinstance(s, dict)}


def ls(t, *args: str) -> list[str]:
    r = t.dbt("ls", *args, "--resource-type", "model", "--output", "name", "--quiet", what="dbt ls")
    return sorted(line.strip() for line in r.out.splitlines() if line.strip())


def definition(t, name: str) -> dict:
    s = selectors(t).get(name)
    t.expect(s, f"selectors.yml has no selector called {name}.", "Each selector needs a name: and a definition:.")
    t.expect((s.get("description") or "").strip(), f"The {name} selector has no description.")
    d = s.get("definition")
    t.expect(isinstance(d, dict), f"{name}'s definition should be a mapping with method:, value: and children:.")
    return d


@check("pii_downstream selects every model built from personal data")
def _(t):
    d = definition(t, "pii_downstream")
    t.expect_equal((d.get("method"), d.get("value")), ("tag", "pii"), "pii_downstream's (method, value)")
    t.expect_equal(
        ls(t, "--selector", "pii_downstream"),
        ls(t, "--select", "tag:pii+"),
        "models selected by pii_downstream",
        "Set children: true so the selection includes everything downstream.",
    )


@check("fresh_sources selects everything downstream of a fresher source")
def _(t):
    d = definition(t, "fresh_sources")
    t.expect_equal(
        (d.get("method"), d.get("value"), d.get("children")),
        ("source_status", "fresher", True),
        "fresh_sources' (method, value, children)",
    )


@submit("a full build, and the freshness results it leaves behind")
def _(t):
    t.dbt("build")
    t.dbt("source", "freshness", expect_ok=False)
    state = t.scratch / "last_run"
    state.mkdir(exist_ok=True)
    shutil.copy(t.scratch / "target" / "sources.json", state / "sources.json")
    t.data["state"] = str(state)


@submit("new payments arrive: fresh_sources builds only what depends on them")
def _(t):
    state = t.data.get("state")
    t.expect(state, "The previous step didn't save the last run's sources.json.")
    t.execute(
        "insert into raw.payments select max(id) + 1, 1, 'card', 'failed', 100, now() at time zone 'UTC'"
        " from raw.payments"
    )
    t.dbt("source", "freshness", expect_ok=False)
    t.expect_equal(
        ls(t, "--selector", "fresh_sources", "--state", state),
        ls(t, "--select", "source:shop.payments+"),
        "models selected by fresh_sources after a payments load",
    )
    t.dbt("build", "--selector", "fresh_sources", "--state", state, what="building the fresh selection")
