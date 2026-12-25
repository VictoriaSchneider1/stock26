import pandas as pd
import pytest

import ml

d = pd.read_csv("data/sales.csv")


def test_missing_day():
    with pytest.raises(ValueError):
        ml.clean(d.drop(index=240))


def test_nonnegative():
    with pytest.raises(ValueError):
        ml.clean(d.assign(units=-1))


def test_lag():
    x = ml.design(d)
    t = d.copy()
    t.loc[300:, "units"] = 1
    pd.testing.assert_frame_equal(x[ml.F].iloc[:245], ml.design(t)[ml.F].iloc[:245])


def test_fit():
    o, m, p = ml.train(d)
    assert (
        len(p) == 84
        and len(m) == 3
        and o["boost"]["mae"] == pytest.approx(24.67226, abs=0.001)
    )
    assert (p.q10 <= p.q50).all() and (p.q50 <= p.q90).all()


def test_bad_rows():
    with pytest.raises(ValueError, match="повторяются"):
        ml.clean(pd.concat([d, d.iloc[:1]]))
    with pytest.raises(ValueError, match="формат"):
        ml.clean(d.assign(date="ошибка"))


def test_constant_window():
    with pytest.raises(ValueError, match="вариации"):
        ml.train(d.assign(units=[10] * (len(d) - 1) + [12]))
