{% docs __overview__ %}
# ShopFlow analytics

ShopFlow sells outdoor gear online. This project turns the raw app data (landed in the
`raw` schema by the EL tool) into tested, documented models.

| Layer | Folder | Materialised as | What it's for |
|---|---|---|---|
| Sources | `staging/_sources.yml` | (raw tables) | what the EL tool loads |
| Staging | `staging/` | views | one clean model per raw table |
| Marts | `marts/` | tables | what people and dashboards query |

Questions? Every model's `meta.owner` says whom to ask.
{% enddocs %}

{% docs order_status %}
Where the order is in its lifecycle. Always lowercase after staging:

| status | meaning |
|---|---|
| `placed` | ordered but not yet paid |
| `shipped` | paid and on its way |
| `completed` | delivered |
| `returned` | sent back after delivery |
| `cancelled` | cancelled before shipping |
| `refunded` | paid, then refunded in full (new in the app's December 2025 release) |
{% enddocs %}
