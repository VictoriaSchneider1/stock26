from math import log, log1p
from statistics import correlation, stdev

from .normalize import normalize


def divergence(values):
    """Дополнение нормированной энтропии до единицы."""
    total = sum(values)
    if not total:
        return 0.0
    shares = [v / total for v in values if v > 0]
    entropy = -sum(s * log(s) for s in shares) / log(len(values))
    return max(0.0, 1 - entropy)


def proportion(a: float, b: float) -> float:
    return a / (a + b) if a + b > 1e-12 else 0.5


def entropy(col: list) -> float:
    # Обратные затраты по (2.13). При нулевом минимуме берём предел.
    return divergence(
        [1 / x for x in col] if min(col) > 0 else [float(x == 0) for x in col]
    )


def objective(risk, regret, mode: str) -> float:
    if mode == "critic":
        x, y = normalize(risk), normalize(regret)
        a, b = stdev(x), stdev(y)
        conflict = 1 - correlation(x, y) if a * b else 1.0
        return proportion(a * conflict, b * conflict)
    if mode == "merec":
        cols = []
        for col in (risk, regret):
            scale = max(col)
            cols.append([-log(max(x / scale, 1e-12)) if scale else 0 for x in col])
        a = b = 0
        for x, y in zip(*cols):
            total = log1p((x + y) / 2)
            a += total - log1p(y / 2)
            b += total - log1p(x / 2)
        return proportion(a, b)
    return proportion(entropy(risk), entropy(regret))


def dematel(pair) -> float:
    # Две встречные дуги, нормировка с запасом для сходимости.
    if len(pair) != 2 or any(v not in range(5) for v in pair):
        raise ValueError("Влияния DEMATEL задаются целыми от 0 до 4.")
    a, b = (v / 5 for v in pair)
    den = 1 - a * b
    t = [[a * b / den, a / den], [b / den, a * b / den]]
    prominence = [sum(t[i]) + sum(row[i] for row in t) for i in range(2)]
    return proportion(*prominence)


def weights(
    risk, regret, w, stress, scheme, ratio, influences
) -> tuple[float, float, float]:
    if scheme not in (
        "combined",
        "manual",
        "bwm",
        "entropy",
        "critic",
        "merec",
        "dematel",
    ):
        raise ValueError("Неизвестный способ взвешивания.")
    obj = objective(risk, regret, scheme)
    subj = (w + (1 + stress) / 2) / 2
    if scheme == "manual":
        weight = w
    elif scheme == "bwm":
        # В паре критериев BWM имеет точное решение с нулевой невязкой.
        if ratio not in range(1, 10) and ratio not in range(-9, 0):
            raise ValueError("Задайте целое отношение BWM от 1 до 9 со знаком.")
        weight = (ratio if ratio > 0 else 1) / (1 + abs(ratio))
    elif scheme == "dematel":
        weight = dematel(influences)
    elif scheme == "combined":
        weight = proportion(subj * obj, (1 - subj) * (1 - obj))
    else:
        weight = obj
    return weight, obj, subj


def additional(criteria: list, orders: list) -> tuple[list, float]:
    effect = [0.0] * len(orders)
    share = 0.0
    if not isinstance(criteria, list) or len(criteria) > 13:
        raise ValueError("Допускается до 13 дополнительных критериев.")
    names = set()
    for c in criteria:
        if c["name"] in names or not c["name"] or not c["unit"]:
            raise ValueError("Нужны разные имена и единицы критериев.")
        names.add(c["name"])
        if (
            c["direction"] not in ("min", "max")
            or c["source"] not in ("ввод", "прогноз", "расчёт")
            or not c["scale"]
        ):
            raise ValueError("Проверьте направление, шкалу и источник.")
        if not 0 <= c["weight"] < 1:
            raise ValueError("Вес должен быть в диапазоне [0, 1).")
        share += c["weight"]
        if c["orders"] != orders:
            raise ValueError("Обновите оценки критериев для нового набора партий.")
        v = c["values"]
        if len(v) != len(orders) or not all(-1e12 <= x <= 1e12 for x in v):
            raise ValueError("Нужна одна конечная оценка для каждой партии.")
        sign = 1 if c["direction"] == "min" else -1
        for i, x in enumerate(normalize([sign * x for x in v])):
            effect[i] += x * c["weight"]
    if share >= 1:
        raise ValueError("Сумма дополнительных весов должна быть меньше 1.")
    return effect, share
