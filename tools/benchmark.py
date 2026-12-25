"""Сопоставимые замеры времени без сети, загрузки модели и запуска Python."""

from statistics import median
from time import perf_counter

import pandas as pd

from decision import solve
from ml.features import design
from ml.predict import quantiles
from ml.registry import load


def measure(title, fn):
    fn()
    elapsed = []
    for _ in range(10):
        start = perf_counter()
        fn()
        elapsed.append(1000 * (perf_counter() - start))
    print(f"{title}, мс. Медиана {median(elapsed):.2f}, максимум {max(elapsed):.2f}")


if __name__ == "__main__":
    d = pd.read_csv("data/sales.csv")
    history = d.units.tail(56).tolist()
    model = load("quantiles.joblib")
    # Один и тот же товарный спрос у всех поставок. Нагрузка из 15 строк.
    batch = pd.concat([design(d).tail(1)] * 15, ignore_index=True)
    measure("CatBoost, три квантили для 15 строк", lambda: quantiles(model, batch))
    for m, k in ((10, 15), (15, 10)):
        orders = list(range(20, 20 + 10 * m, 10))
        cs = [
            {
                "name": f"К{i}",
                "unit": "балл",
                "scale": "интервальная",
                "source": "ввод",
                "direction": "min",
                "weight": 0.02,
                "orders": orders,
                "values": [(x + i) % 7 for x in orders],
            }
            for i in range(k - 2)
        ]
        measure(
            f"{m} партий, {k} критериев, 1000 испытаний",
            lambda orders=orders, cs=cs: solve(
                [81, 120, 146], orders, history, criteria=cs
            ),
        )
