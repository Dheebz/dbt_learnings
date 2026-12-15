def model(dbt, session):
    """Put every customer in one segment: vip, regular or no_orders."""
    dbt.config(materialized="table")

    # Set in _marts__models.yml, so it can change without touching this code.
    vip_threshold = dbt.config.get("vip_threshold")

    customers = dbt.ref("customer_orders").df()

    customers["segment"] = "regular"
    customers.loc[customers["number_of_orders"] == 0, "segment"] = "no_orders"
    customers.loc[customers["lifetime_value"] >= vip_threshold, "segment"] = "vip"

    return customers[["customer_id", "number_of_orders", "lifetime_value", "segment"]]
