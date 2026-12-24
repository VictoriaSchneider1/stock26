import pandas as pd


def clean(d: pd.DataFrame) -> pd.DataFrame:
    x = d[["date", "units"]].copy()
    x["date"] = pd.to_datetime(x.date).dt.normalize()
    x["units"] = pd.to_numeric(x.units)
    x = x.sort_values("date").reset_index(drop=True)
    if (
        len(x) < 540
        or x.isna().any().any()
        or not x.date.diff()[1:].eq(pd.Timedelta(days=1)).all()
    ):
        raise ValueError("Нужно от 540 последовательных дней без пропусков и повторов.")
    if (
        not x.units.between(0, 100000).all()
        or (x.units % 1 != 0).any()
        or x.units.sum() == 0
    ):
        raise ValueError("Проверьте целочисленные количества от 0 до 100000.")
    x.units = x.units.astype(int)
    return x


def summary(d: pd.DataFrame) -> dict:
    x = clean(d)
    return dict(
        days=len(x),
        duplicates=int(x.date.duplicated().sum()),
        missing=int(x.isna().sum().sum()),
        zeros=int((x.units == 0).sum()),
        avg=round(float(x.units.mean()), 2),
        minimum=int(x.units.min()),
        maximum=int(x.units.max()),
    )
