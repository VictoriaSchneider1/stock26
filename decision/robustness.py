from random import Random

from .normalize import normalize
from .regret import expected
from .risk import tail
from .scenarios import SEED, sample


def scores(matrix, gaps, p, alpha):
    risk = [tail(row, p, alpha) for row in matrix]
    regret = expected(gaps, p)
    return risk, regret


def smaa(matrix, gaps, alpha, weight, n, penalty, share) -> list[list[float]]:
    """Индексы приемлемости рангов. При ничьей делим места поровну."""
    rng = Random(SEED)
    size = len(matrix)
    counts = [[0.0] * size for _ in matrix]
    low, high = max(0, weight - 0.2), min(1, weight + 0.2)
    for _ in range(n):
        p = sample(rng)
        risk, regret = scores(matrix, gaps, p, alpha)
        w = rng.uniform(low, high)
        pairs = zip(normalize(risk), normalize(regret))
        values = [
            round((1 - share) * (w * a + (1 - w) * b) + extra, 10)
            for (a, b), extra in zip(pairs, penalty)
        ]
        for i, value in enumerate(values):
            first = sum(other < value for other in values)
            tied = values.count(value)
            for j in range(first, first + tied):
                counts[i][j] += 1 / tied
    return [[v / n for v in row] for row in counts]
