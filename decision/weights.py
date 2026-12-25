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


def influence(pair) -> tuple[float, float, float]:
    # Две встречные дуги, нормировка с запасом для сходимости.
    if (
        not isinstance(pair, (list, tuple))
        or len(pair) != 2
        or any(type(v) is not int or v not in range(5) for v in pair)
    ):
        raise ValueError("Влияния DEMATEL задаются целыми от 0 до 4.")
    # Если обе дуги равны, деление на максимум дало бы вырожденную I-X.
    scale = max(pair) if pair[0] != pair[1] else max(pair) + 1
    a, b = (v / scale for v in pair)
    den = 1 - a * b
    t = [[a * b / den, a / den], [b / den, a * b / den]]
    prominence = [sum(t[i]) + sum(row[i] for row in t) for i in range(2)]
    return proportion(*prominence), prominence[0], t[0][1] - t[1][0]


def dematel(pair) -> float:
    return influence(pair)[0]


def weights(
    risk, regret, w, stress, scheme, ratio, influences
) -> tuple[float, float, float]:
    if scheme not in (
        "combined",
        "manual",
        "bwm",
        "fuzzy",
        "entropy",
        "critic",
        "merec",
        "dematel",
    ):
        raise ValueError("Неизвестный способ взвешивания.")
    if type(ratio) is not int or not 1 <= abs(ratio) <= 9:
        raise ValueError("Укажите для BWM целое число от −9 до −1 или от 1 до 9.")
    network = dematel(influences)
    obj = objective(risk, regret, scheme)
    subj = (w + (1 + stress) / 2) / 2
    if scheme == "manual":
        weight = w
    elif scheme in ("bwm", "fuzzy"):
        # В паре критериев BWM имеет точное решение с нулевой невязкой.
        r = abs(ratio)
        # Для двух критериев при каждом отношении r веса равны r/(1+r) и 1/(1+r).
        # В нечёткой версии берём центроид треугольного приближения веса.
        levels = [r - 1, r, min(9, r + 1)] if scheme == "fuzzy" and r > 1 else [r]
        best = sum(x / (1 + x) for x in levels) / len(levels)
        weight = best if ratio > 0 else 1 - best
    elif scheme == "dematel":
        weight = network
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
    if share >= 1 - 1e-12:
        raise ValueError("Сумма дополнительных весов должна быть меньше 1.")
    return effect, share
