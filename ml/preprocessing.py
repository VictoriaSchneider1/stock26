import pandas as pd


def clean(d: pd.DataFrame) -> pd.DataFrame:
    x = d[["date", "units"]].copy()
    if pd.api.types.is_numeric_dtype(x.date):
        raise ValueError("Для даты используйте ГГГГ-ММ-ДД или ячейки Excel с датой.")
    try:
        dates = pd.to_datetime(x.date, errors="coerce")
        if dates.dt.tz is not None:
            raise ValueError
        x["date"] = dates.dt.normalize()
        x["units"] = pd.to_numeric(x.units, errors="coerce")
    except (AttributeError, ValueError, TypeError, OverflowError) as exc:
        raise ValueError(
            "Проверьте типы date и units. Используйте местные даты без часового пояса."
        ) from exc
    if x.isna().any().any():
        raise ValueError(
            "Проверьте пустые поля, формат даты и числовые значения units."
        )
    if x.date.duplicated().any():
        raise ValueError(
            "В данных повторяются дни. Оставьте одну строку на каждую дату."
        )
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
    return {
        "days": len(x),
        "duplicates": int(x.date.duplicated().sum()),
        "missing": int(x.isna().sum().sum()),
        "zeros": int((x.units == 0).sum()),
        "avg": round(float(x.units.mean()), 2),
        "minimum": int(x.units.min()),
        "maximum": int(x.units.max()),
    }
