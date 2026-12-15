# Activity: Feel the "before dbt" world

## Objective

Load ShopFlow's raw data into your local warehouse, then write the kind of ad-hoc SQL query
that dbt exists to replace: **successful revenue per order status**.

## Instructions

0. **Set up your shell (once).** The lab pins its tools with mise. Let mise put them on your
   `PATH` whenever you're inside this repo:

   ```bash
   echo 'eval "$(mise activate zsh)"' >> ~/.zshrc   # bash: ~/.bashrc and `activate bash`
   exec $SHELL                                      # reload, then cd back into the repo
   duckdb --version && dbt --version                # both should work now
   ```

   Prefer not to? Prefix commands with `mise exec --` instead (e.g. `mise exec -- dbt --version`).

1. **Load the raw data.** This is the lab's "EL" step, the job an ingestion tool would do:

   ```bash
   mise run lab:load
   ```

   You should see five `raw.*` tables and their row counts. The warehouse is a single file:
   `workspace/warehouse/shopflow.duckdb`.

2. **Explore it.** Open a SQL shell on the warehouse:

   ```bash
   mise run lab:sql
   ```

   Then try:

   ```sql
   show all tables;
   select * from raw.orders limit 5;
   select status, count(*) from raw.orders group by 1;
   select * from raw.payments where order_id = 2;
   .quit
   ```

   Notice the status casing, and that order 2 has a **failed** payment followed by a retry.

3. **Write the query** in `workspace/explore/revenue_by_status.sql` (a starter is waiting for
   you there). It must return exactly three columns:

   | column | meaning |
   |---|---|
   | `status` | the order status, **lowercased** (so `Completed`, `COMPLETED` and `completed` are one group) |
   | `orders` | number of distinct orders |
   | `revenue` | sum of **successful** payments, in **dollars** (the raw amounts are cents) |

   Sort by `revenue`, highest first.

4. Run it in the SQL shell to see your answer. `lab:sql` starts in the repo root, so you can run your file
   with `.read workspace/explore/revenue_by_status.sql`, or just paste the query.

## Expected outcome

Four rows (`completed`, `shipped`, `returned`, `cancelled`). `placed` orders haven't been paid
yet, so they have no successful payments. `completed` comes first with the most revenue.

## Validation

- **Run checks** confirms the raw data is loaded and your file reads from the right tables.
- **Submit** loads a *fresh* warehouse, runs your query against it and compares every row
  with the expected answer.

> 💡 **Lock errors?** DuckDB allows one writer at a time. If `lab:load` complains that the file
> is locked, quit any open `duckdb` shell first.
