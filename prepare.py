"""python prepare.py путь/к/olist.zip  (из корня проекта)"""

import sys
import zipfile

import pandas as pd


def prepare(archive):
    with zipfile.ZipFile(archive) as z:

        def load(table, cols):
            return pd.read_csv(
                z.open(f"olist_{table}_dataset.csv"), usecols=cols.split()
            )

        orders = load("orders", "order_id order_purchase_timestamp")
        lines = load("order_items", "order_id product_id")
        products = load("products", "product_id product_category_name")
    selected = products.query("product_category_name == 'informatica_acessorios'")
    x = lines.merge(selected, on="product_id", validate="m:1").merge(
        orders, on="order_id", validate="m:1"
    )
    days = pd.date_range("2017-01-01", "2018-08-19", name="date")
    dated = pd.to_datetime(x.order_purchase_timestamp).dt.normalize()
    rows = x[dated.isin(days)]
    print(
        len(orders),
        len(lines),
        len(products),
        len(rows),
        rows.product_id.nunique(),
        rows.order_id.nunique(),
    )
    return (
        dated.value_counts().reindex(days, fill_value=0).rename("units").reset_index()
    )


if __name__ == "__main__":
    prepare(sys.argv[1]).to_csv("data/sales.csv", index=False, lineterminator="\n")
