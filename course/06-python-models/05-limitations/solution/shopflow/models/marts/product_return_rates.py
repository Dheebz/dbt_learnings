# What share of each product's units comes back?


def model(dbt, session):
    dbt.config(materialized="table")  # Python models are tables (or incremental): never views

    # One literal dbt.ref() per parent: dbt reads them from the code to build the DAG.
    items = dbt.ref("stg_order_items").df()
    orders = dbt.ref("stg_orders").df()
    products = dbt.ref("stg_products").df()  # no Jinja in Python models

    lines = items.merge(orders[["order_id", "status"]], on="order_id")
    lines["returned_quantity"] = lines["quantity"].where(lines["status"] == "returned", 0)

    by_product = lines.groupby("product_id", as_index=False).agg(
        units_sold=("quantity", "sum"),
        units_returned=("returned_quantity", "sum"),
    )
    by_product["return_rate"] = by_product["units_returned"] / by_product["units_sold"]

    return products[["product_id", "product_name"]].merge(by_product, on="product_id")
