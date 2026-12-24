"""Расчёт недельного заказа для сервера и автономного режима Pyodide."""
from math import ceil, isfinite, log, sqrt
from random import Random
from statistics import mean, stdev

HORIZON = 7
SEED = 26
# Ближайшие уровни P10, P50 и P90 разделены границами 0,30 и 0,70.
MASS = (0.3, 0.4, 0.3)


def dynamic(series, delay, target):
    """Суточный баланс. Потерянные заказы не переносятся."""
    if type(delay) is not int or delay < 1 or target < 0:
        raise ValueError("Проверьте срок поставки и целевой запас.")
    stock, queue = target, [0] * delay
    path = []
    for day, demand in enumerate(series, 1):
        delivery = queue.pop(0)
        stock += delivery
        sold = min(stock, demand)
        stock -= sold
        lost = demand - sold
        order = max(0, target - stock - sum(queue))
        queue.append(order)
        path.append([day, demand, delivery, stock, lost, order])
    return path


def tail(loss, p, alpha):
    """CVaR дискретных потерь с частичным отбором граничного исхода."""
    if not 0 < alpha < 1 or not loss or len(loss) != len(p):
        raise ValueError("Проверьте уровень CVaR и число сценариев.")
    if any(v < 0 or not isfinite(v) for v in p) or abs(sum(p)-1) > 1e-10:
        raise ValueError("Сумма вероятностей должна равняться единице.")
    mass = 1 - alpha
    total = 0
    for cost, prob in sorted(zip(loss, p), reverse=True):
        portion = min(mass, prob)
        total += portion * cost
        mass -= portion
        if mass <= 0:
            break
    return total / (1 - alpha)


def normalize(values):
    lo, hi = min(values), max(values)
    if hi == lo:
        return [0.0] * len(values)
    return [(v - lo) / (hi - lo) for v in values]


def divergence(values):
    """Дополнение нормированной энтропии до единицы."""
    total = sum(values)
    if not total:
        return 0.0
    shares = [v / total for v in values if v > 0]
    entropy = -sum(s * log(s) for s in shares) / log(len(values))
    return max(0.0, 1 - entropy)


def costs(q, orders, stock, hold, short):
    """Строка — поставка, столбец — сценарий спроса."""
    return [[hold * max(0, stock + a - d) + short * max(0, d - stock - a)
             for d in q] for a in orders]


def scores(matrix, gaps, p, alpha):
    risk = [tail(row, p, alpha) for row in matrix]
    regret = [sum(pi * v for pi, v in zip(p, row)) for row in gaps]
    return risk, regret


def smaa(matrix, gaps, alpha, weight, n):
    """Индексы приемлемости рангов. При ничьей делим места поровну."""
    rng = Random(SEED)
    size = len(matrix)
    counts = [[0.0] * size for _ in matrix]
    low, high = max(0, weight - 0.2), min(1, weight + 0.2)
    for _ in range(n):
        # Нормированные гамма-величины дают Dirichlet(12, 16, 12).
        draw = [rng.gammavariate(40 * v, 1) for v in MASS]
        total = sum(draw)
        p = [v / total for v in draw]
        risk, regret = scores(matrix, gaps, p, alpha)
        w = rng.uniform(low, high)
        pairs = zip(normalize(risk), normalize(regret))
        values = [round(w * a + (1 - w) * b, 10) for a, b in pairs]
        for i, value in enumerate(values):
            first = sum(other < value for other in values)
            tied = values.count(value)
            for j in range(first, first + tied):
                counts[i][j] += 1 / tied
    return [[v / n for v in row] for row in counts]


def validate(q, orders, history, stock, hold, short, alpha, w, n):
    if type(n) is not int or not 1 <= n <= 100000:
        raise ValueError("Число испытаний должно быть от 1 до 100 000.")
    if not all(isinstance(x, (list, tuple)) for x in (q, orders, history)):
        raise ValueError("Квантили, партии и история должны быть списками.")
    if len(q) != 3 or not 2 <= len(orders) <= 15 or len(history) < 2:
        raise ValueError("Нужны три прогноза, 2–15 партий и история спроса.")
    for v in [*q, *orders, *history, stock, hold, short, alpha, w]:
        if type(v) not in (int, float) or not 0 <= v <= 10_000_000:
            raise ValueError("Значения должны быть числами от 0 до 10 млн.")
    if not q[0] <= q[1] <= q[2]:
        raise ValueError("Соблюдайте порядок P10 ≤ P50 ≤ P90.")
    if len(set(orders)) != len(orders):
        raise ValueError("Объёмы поставок не должны повторяться.")
    if any(v != int(v) for v in [*orders, stock, *history]):
        raise ValueError("Используйте целые количества товара.")
    if not (0 < alpha < 1 and 0 <= w <= 1 and min(short, hold) > 0):
        raise ValueError("Проверьте уровень риска, вес и ставки.")


def solve(q, orders, history, stock=20, hold=40, short=160, alpha=0.8,
          w=0.5, n=1000):
    """Сравнение партий в штуках при ставках в рублях за единицу."""
    validate(q, orders, history, stock, hold, short, alpha, w, n)
    matrix = costs(q, orders, stock, hold, short)
    best = list(map(min, zip(*matrix)))
    gaps = [[v - b for v, b in zip(row, best)] for row in matrix]
    risk, regret = scores(matrix, gaps, MASS, alpha)
    a, b = divergence(risk), divergence(regret)
    obj = a / (a + b) if a + b > 1e-10 else 0.5

    safety = 1.645 * stdev(history) * sqrt(HORIZON)
    target = ceil(mean(history) * HORIZON + safety)
    path = dynamic(history, HORIZON, target)
    stress = sum(row[4] for row in path) / max(sum(history), 1)
    weight = 0.5 * w + 0.3 * obj + 0.2 * (0.5 + 0.5 * stress)
    ranks = smaa(matrix, gaps, alpha, weight, n)

    rows = []
    for i, order in enumerate(orders):
        rows.append(dict(order=order, cost=matrix[i], cvar=risk[i],
                         regret=regret[i], first=100 * ranks[i][0],
                         ranks=ranks[i]))
    # При равенстве частоты и сожаления выбираем меньшую партию.
    winner = min(rows, key=lambda r: (-r['first'], r['regret'], r['order']))
    return dict(rows=rows, choice=winner['order'], classic=max(0, target-stock),
                safety=safety, stress=stress, weight=weight, obj=obj, path=path)
