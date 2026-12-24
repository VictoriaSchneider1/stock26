def gaps(matrix: list[list[float]]) -> list[list[float]]:
    best = list(map(min, zip(*matrix)))
    return [[v - b for v, b in zip(row, best)] for row in matrix]


def expected(gaps: list[list[float]], p: list[float]) -> list[float]:
    return [sum(pi * v for pi, v in zip(p, row)) for row in gaps]
