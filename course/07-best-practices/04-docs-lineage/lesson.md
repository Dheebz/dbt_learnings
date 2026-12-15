# Lesson 7.4: Documentation and lineage

## Learning objectives

- What `dbt docs generate` builds, and what `manifest.json` and `catalog.json` each contribute.
- How to read lineage, upstream and downstream, in the docs and with selectors.
- How exposures put dashboards and applications in the DAG.

## The concept

You've been writing documentation since Module 2: descriptions, doc blocks, column properties.
`dbt docs` turns it into a website:

```bash
dbt docs generate        # writes target/manifest.json, target/catalog.json and target/index.html
dbt docs serve --port 8081
```

The site combines two files:

| File | Comes from | Contains |
|---|---|---|
| `manifest.json` | your project | descriptions, tests, config, SQL, and the DAG |
| `catalog.json` | the warehouse, queried by `docs generate` | each relation's actual columns, types and (on some adapters) size |

## Why it matters

Two questions come up every week in a data team:

- **Upstream**: "Where does this number on the dashboard come from?"
- **Downstream**: "If I change `stg_payments`, what breaks?"

dbt answers both from the DAG. But the DAG ends at the marts, and the things people actually look
at (dashboards, apps, notebooks) are outside dbt. **Exposures** add them to the DAG.

## How it works

### Exposures

```yaml
exposures:
  - name: revenue_dashboard
    label: Revenue dashboard
    type: dashboard            # dashboard, notebook, analysis, ml or application
    maturity: high             # low, medium or high: how much people rely on it
    url: https://bi.shopflow.example/dashboards/revenue
    description: The finance team's weekly revenue review.
    depends_on:
      - ref('revenue_by_status')
      - ref('revenue_by_country')
    owner:
      name: Finance Analytics
      email: finance-analytics@shopflow.example
```

An exposure isn't built: dbt doesn't run anything for it. It's a node in the DAG that says "this
thing outside dbt reads these models", and who to tell when they change.

### Lineage with selectors

The graph operators from lesson 1.8 work with exposures:

```bash
dbt ls --select +exposure:revenue_dashboard              # everything the dashboard depends on
dbt build --select +exposure:revenue_dashboard           # refresh and test just that
dbt ls --select stg_payments+ --resource-type exposure   # which exposures stg_payments feeds
```

That last command is the question to ask before any change: if it lists a `maturity: high`
dashboard, tell its owner.

### Lineage in the docs site

Every page in the docs site has a lineage graph (the button at the bottom right). Click a node to
open it. Select `+exposure:revenue_dashboard` in the graph's filter box, and you see the same set
as the command above, drawn, with sources on the left and exposures on the right.

### Static docs

`dbt docs generate --static` also writes `target/static_index.html`: the whole site in one file,
with the manifest and catalog inside it. You can email it or attach it to a ticket, and it opens
without a server.

### What dbt Core doesn't do

dbt Core's lineage is **model-level**: it knows `revenue_by_status` reads `int_orders`, not which
columns. Column-level lineage needs dbt Cloud (dbt Explorer) or another tool.

## Common mistakes

- **Exposures nobody maintains.** Declare the ones that matter (`maturity: high`), with an owner.
- **Changing a model without checking downstream**: `dbt ls --select model+` takes a second.
- **Serving docs that are out of date**: regenerate them in CI or the production job (lesson 7.6).
- **Empty descriptions**: the docs site only shows what you wrote.

## Key takeaways

- `dbt docs generate` combines the manifest (your project) and the catalog (the warehouse).
- Lineage runs both ways: `+model` is upstream, `model+` is downstream.
- Exposures add dashboards and apps to the DAG, with owners and maturity.
- `--select +exposure:name` builds exactly what a dashboard needs.

## Knowledge check

1. Where do column data types in the docs site come from?
   - [ ] manifest.json
   - [x] catalog.json, which dbt docs generate reads from the warehouse
   - [ ] The YAML descriptions
   > The catalog is what's actually in the warehouse. The manifest is what you declared.

2. What does dbt run for an exposure?
   - [x] Nothing: it's a node in the DAG, not something dbt builds
   - [ ] A query against the dashboard
   - [ ] The models it depends on, automatically
   > Exposures document what reads your models. Select +exposure:x to build its parents.

3. Which command lists the dashboards stg_payments feeds?
   - [ ] dbt ls --select +stg_payments --resource-type exposure
   - [x] dbt ls --select stg_payments+ --resource-type exposure
   > A trailing + means downstream, and exposures are downstream of the models they use.
