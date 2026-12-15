def model(dbt, session):
    """How many orders are placed on each day of the week."""
    dbt.config(materialized="table")

    orders = dbt.ref("stg_orders").df()  # a pandas DataFrame

    orders["weekday_number"] = orders["order_date"].dt.dayofweek + 1  # Monday = 1
    orders["weekday"] = orders["order_date"].dt.day_name()

    return (
        orders.groupby(["weekday_number", "weekday"], as_index=False)
        .agg(number_of_orders=("order_id", "count"))
        .sort_values("weekday_number")
    )
