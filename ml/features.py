import pandas as pd

from .preprocessing import clean

Q = [0.1, 0.5, 0.9]
F = ["last", "week", "before", "month", "spread", "weekday", "month_no", "trend"]
LABELS = [
    "Вчера",
    "7 дней",
    "Пред. неделя",
    "28 дней",
    "Разброс",
    "День недели",
    "Месяц",
    "Тренд",
]


def design(d: pd.DataFrame) -> pd.DataFrame:
    x = clean(d).set_index("date").units
    x = x.reindex(pd.date_range(x.index[0], periods=len(x) + 1))
    h = x.shift(1)
    f = pd.DataFrame(index=x.index)
    f["last"] = h
    f["week"] = h.rolling(7).sum()
    f["before"] = f.week.shift(7)
    f["month"] = h.rolling(28).sum()
    f["spread"] = h.rolling(28).std()
    f["weekday"] = x.index.weekday
    f["month_no"] = x.index.month
    f["trend"] = f.week - f.before
    f["target"] = x.rolling(7).sum().shift(-6)
    # Квантили недельных сумм за последние восемь непересекающихся недель.
    hist = pd.concat([f.week.shift(i * 7) for i in range(8)], axis=1)
    for a in Q:
        f[str(a)] = hist.quantile(a, axis=1)
    return f.iloc[56:].copy()
