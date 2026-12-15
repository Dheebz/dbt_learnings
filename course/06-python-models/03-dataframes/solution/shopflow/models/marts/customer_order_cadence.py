def model(dbt, session):
    """How often each repeat customer orders: the median number of days between their orders."""
    dbt.config(materialized="table")

    orders = dbt.ref("stg_orders").df().sort_values(["customer_id", "order_date", "order_id"])

    # Days since the same customer's previous order (NaN for their first order).
    orders["days_since_previous"] = orders.groupby("customer_id")["order_date"].diff().dt.days

    cadence = orders.groupby("customer_id", as_index=False).agg(
        number_of_orders=("order_id", "count"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
        median_days_between_orders=("days_since_previous", "median"),
    )
    cadence = cadence[cadence["number_of_orders"] >= 2]

    # pandas turned DATE into datetime64. Turn it back, or the table gets TIMESTAMP columns.
    cadence["first_order_date"] = cadence["first_order_date"].dt.date
    cadence["last_order_date"] = cadence["last_order_date"].dt.date

    return cadence
