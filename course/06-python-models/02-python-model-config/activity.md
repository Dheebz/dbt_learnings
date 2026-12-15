# Activity: Customer segments with a configurable threshold

## Objective

Marketing wants every customer in a segment, and they'll keep changing what counts as a VIP. Build
`customer_segments` in Python, with the threshold as configuration.

## Instructions

1. Create `models/marts/customer_segments.py`:
   - read `customer_orders` with `dbt.ref(...).df()`;
   - read the threshold with `dbt.config.get("vip_threshold")`;
   - add `segment`: `vip` when `lifetime_value` is at least the threshold, `no_orders` when
     `number_of_orders` is 0, otherwise `regular`;
   - return `customer_id`, `number_of_orders`, `lifetime_value` and `segment`.
2. In `models/marts/_marts__models.yml`, add `customer_segments` with:
   - a description;
   - `config: {vip_threshold: 500}` (and `meta: {owner: marketing}`, if you like);
   - `unique` and `not_null` on `customer_id`, and `not_null` and `accepted_values` on `segment`.
3. Build it, and count the segments:

   ```bash
   dbt build --select +customer_segments
   dbt show --inline "select segment, count(*) from {{ ref('customer_segments') }} group by 1"
   ```

4. Change `vip_threshold` to 1000 in YAML, rebuild just this model, and count again. Then set it
   back to 500.

## Files

- `workspace/shopflow/models/marts/customer_segments.py` (new)
- `workspace/shopflow/models/marts/_marts__models.yml`

## Expected outcome

Three segments that add up to every customer, and fewer VIPs at 1000 than at 500.

## Validation

- **Run checks**: a Python model built from `customer_orders`; `vip_threshold: 500` in its YAML,
  read with `dbt.config.get`, and no `500` in the code; a description and the four tests.
- **Submit**: it builds and its segments match the same rule in SQL. The grader then sets
  `vip_threshold: 1000` in your YAML and checks that the segments follow.
