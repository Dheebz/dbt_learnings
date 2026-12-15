# What share of each product's units comes back? A Python model with four mistakes in it.
# Lesson 6.5: dbt will tell you about them one at a time. Read each error, fix it, run again.


def model(dbt, session):
    dbt.config(materialized="view")

    frames = {}
    for name in ["stg_order_items", "stg_orders"]:
        frames[name] = dbt.ref(name).df()
    items, orders = frames["stg_order_items"], frames["stg_orders"]
    products = {{ ref("stg_products") }}.df()

    lines = items.merge(orders[["order_id", "status"]], on="order_id")
    lines["returned_quantity"] = lines["quantity"].where(lines["status"] == "returned", 0)

    by_product = lines.groupby("product_id", as_index=False).agg(
        units_sold=("quantity", "sum"),
        units_returned=("returned_quantity", "sum"),
    )
    by_product["return_rate"] = by_product["units_returned"] / by_product["units_sold"]

    result = products[["product_id", "product_name"]].merge(by_product, on="product_id")
    print(result.head())
