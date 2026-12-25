import pandas as pd
import pytest

from decision import dynamic, solve, tail

d = pd.read_csv("data/sales.csv")


def calc(**kw):
    return solve(
        [80, 120, 150], [60, 80, 100, 120, 140], d.units.tail(56).tolist(), **kw
    )


def test_partial_tail():
    assert tail([0, 50, 100], [0.5, 0.4, 0.1], 0.8) == pytest.approx(75)


def test_risk():
    assert [r["cvar"] for r in calc()["rows"]] == pytest.approx(
        [11200, 8000, 4800, 2400, 3200]
    )


def test_regret():
    assert [r["regret"] for r in calc()["rows"]] == pytest.approx(
        [5800, 3800, 1800, 1400, 1600]
    )


def test_ranks():
    assert sum(i["first"] for i in calc()["rows"]) == pytest.approx(100)


def test_winner():
    assert calc()["choice"] == 120


def test_level():
    with pytest.raises(ValueError):
        calc(alpha=1)


def test_balance():
    last = 140
    for _, demand, supply, stock, lost, order in dynamic(d.units, 7, 140):
        assert stock == last + supply - demand + lost
        last = stock


def test_determinism():
    assert calc() == calc()


def test_equal_costs():
    s = solve([1, 2, 3], [1, 2], [1] * 56, stock=0, hold=1, short=1)
    assert all(sum(i["ranks"]) == pytest.approx(1) for i in s["rows"])


def test_tied_ranks():
    # Равные затраты при единственном уровне спроса.
    out = solve([10] * 3, [11, 9], [10] * 56, stock=0, hold=1, short=1)
    assert all(r["ranks"] == [0.5, 0.5] for r in out["rows"])
    assert out["choice"] == 9


def test_rank_columns():
    for rank in zip(*(r["ranks"] for r in calc()["rows"])):
        assert sum(rank) == pytest.approx(1.0)


def test_inputs():
    for q, orders, history in [
        ([20, 10, 30], [1, 2], [1, 2]),
        ([1, 2, 3], [4, 4], [1, 2]),
        ([1, 2, 3], [4, 5], [1, -2]),
        ([1, 2, 3], [4, 5], [1]),
    ]:
        with pytest.raises(ValueError):
            solve(q, orders, history)
    with pytest.raises(ValueError):
        tail([100, 200], [0.2, 0.5], 0.8)


def test_stock_shift():
    h = d.units.tail(56).tolist()
    for stock, expected in [(20, 120), (40, 100)]:
        out = solve([81, 120, 146], [60, 80, 100, 120, 140], h, stock=stock)
        assert out["choice"] == expected
        assert out["classic"] == expected
        assert out["safety"] == pytest.approx(30.21681461)


def test_product():
    v = calc()
    a = v["obj"] * v["subj"]
    b = (1 - v["obj"]) * (1 - v["subj"])
    assert v["weight"] == pytest.approx(a / (a + b))
    assert v["weight"] == pytest.approx(0.5563255456)


def test_methods():
    for key in ["manual", "bwm", "entropy", "critic", "merec", "dematel"]:
        assert 0 <= calc(scheme=key)["weight"] <= 1
    assert calc(scheme="bwm", ratio=-4)["weight"] == pytest.approx(0.2)
    with pytest.raises(ValueError):
        calc(scheme="bwm", ratio=0)


def test_scores():
    item = {
        "name": "Срок",
        "unit": "дни",
        "direction": "min",
        "scale": "отношений",
        "source": "ввод",
        "weight": 0.95,
        "orders": [60, 80, 100, 120, 140],
        "values": [1, 5, 6, 7, 8],
    }
    assert calc(criteria=[item])["choice"] == 60
    item["direction"] = "max"
    assert calc(criteria=[item])["choice"] == 140
    with pytest.raises(ValueError):
        calc(criteria=[item, dict(item, name="Другая")])


def test_experts():
    from decision.structure import expert_weight

    assert expert_weight("А 1/1/1, Б 0/1/0", "1 0") == pytest.approx(0.75)


def test_bundle():
    from pathlib import Path

    from tools.build_pwa import artifact

    assert Path("app/static/decision.zip").read_bytes() == artifact()


def test_reference_cases():
    import json
    from pathlib import Path

    x = json.loads(Path("data/run.json").read_text(encoding="utf8"))
    for q, expected in [([81, 120, 146], 99.9), ([76, 111, 135], 51.5)]:
        r = solve(q, [60, 80, 100, 120, 140], x["last56"])
        assert r["rows"][3]["first"] == pytest.approx(expected, abs=0.001)


def test_network():
    from decision.weights import influence

    assert influence([2, 1]) == pytest.approx((0.5, 5, 1))
    assert influence([0, 0]) == pytest.approx((0.5, 0, 0))
    assert influence([4, 4])[2] == 0
    with pytest.raises(ValueError):
        calc(influences=[5, 0])


def test_fuzzy():
    mid = (3 / 4 + 4 / 5 + 5 / 6) / 3
    assert calc(scheme="fuzzy", ratio=4)["weight"] == pytest.approx(mid)
    assert calc(scheme="fuzzy", ratio=-4)["weight"] == pytest.approx(1 - mid)
    with pytest.raises(ValueError):
        calc(scheme="bwm", ratio=0)
