# Written in a hurry by someone who prefers pandas. Lesson 6.4 asks: should this be Python at all?
def model(dbt, session):
    dbt.config(materialized="table")

    payments = dbt.ref("stg_payments").df()
    paid = payments[payments["status"] == "success"]

    by_method = paid.groupby("payment_method", as_index=False).agg(
        number_of_payments=("payment_id", "count"),
        total_amount=("amount", "sum"),
    )
    by_method["share_of_revenue"] = by_method["total_amount"] / by_method["total_amount"].sum()

    return by_method.sort_values("total_amount", ascending=False)
