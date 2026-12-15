# Activity: Describe the warehouse in YAML

## Objective

Before writing any dbt YAML, practise the language itself. Finish
`workspace/explore/warehouse.yml` so that it **parses to exactly the data you mean**, with every
type right.

## Instructions

1. Start the lesson to get the starter file, then, from the repo root, parse it and **look at the types**:

   ```bash
   python -c "import yaml, pprint; pprint.pprint(yaml.safe_load(open('workspace/explore/warehouse.yml')))"
   ```

   Three values are not what they look like. Find them.
2. Make the file match this brief:

   | key | value |
   |---|---|
   | `project` | the string `shopflow` |
   | `dbt_version` | the **string** `1.10` |
   | `adapter` | the string `duckdb` |
   | `schemas` | the list `raw`, `main` |
   | `load_time` | the **string** `10:30` |
   | `countries` | the list of strings `GB`, `US`, `DE`, `NO` |
   | `tables` | a list of five mappings, each with `name`, `rows` (an integer) and `primary_key: id` |
   | `notes` | a string of **at least two lines**, line breaks kept |

   The tables and their row counts: `customers` 120, `orders` 400, `order_items` 750,
   `products` 20, `payments` 398. (Check them yourself with `mise run lab:sql` if you like.)
3. Re-run the parse command until the output is exactly what you meant.

## Files

- `workspace/explore/warehouse.yml`

## Expected outcome

```python
{
    "adapter": "duckdb",
    "countries": ["GB", "US", "DE", "NO"],
    "dbt_version": "1.10",
    "load_time": "10:30",
    "notes": "Raw data lands in ...\ndbt builds ...\n",
    "project": "shopflow",
    "schemas": ["raw", "main"],
    "tables": [{"name": "customers", "primary_key": "id", "rows": 120}, ...],
}
```

## Validation

- **Run checks** parses your file with the same YAML 1.1 rules dbt uses and checks every key's
  **value and type**.
- **Submit** also builds your dbt project on a fresh warehouse, to confirm nothing else broke.
