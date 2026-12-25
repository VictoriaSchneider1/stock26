"""Ретроспективное сравнение независимых недель, без переноса запасов между испытаниями."""

import pandas as pd

from decision import solve


def compare(predictions=None):
    d = pd.read_csv("data/sales.csv", index_col=0).units
    if predictions is None:
        p = pd.read_csv("data/check.csv", index_col=0)
    else:
        p = predictions.copy()
        p.index = pd.to_datetime(p.index).strftime("%Y-%m-%d")
    records = []
    for dt, r in p.iloc[::7].iterrows():
        h = d[d.index < dt].tail(56).tolist()

        def test(q, h=h):
            return solve([round(i) for i in q], [60, 80, 100, 120, 140], h)

        b = test([r.q10, r.q50, r.q90])
        emp = (
            pd.Series([sum(h[i : i + 7]) for i in range(0, 56, 7)])
            .quantile([0.1, 0.5, 0.9])
            .tolist()
        )
        orders = {
            "boost": b["choice"],
            "base": test(emp)["choice"],
            "classic": b["classic"],
            "fixed": 100,
        }

        def loss(q, r=r):
            x = q + 20 - r.target
            return max(40 * x, -160 * x)

        records.append(
            dict(
                date=dt,
                target=int(r.target),
                **orders,
                **{k + "_cost": loss(q) for k, q in orders.items()},
            )
        )
    return pd.DataFrame(records)


if __name__ == "__main__":
    t = compare()
    print(t.to_string(index=False))
    print(t.mean(numeric_only=True))
    t.to_csv("data/weeks.csv", index=False)
