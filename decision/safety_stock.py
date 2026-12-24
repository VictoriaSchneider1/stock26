from math import ceil, sqrt
from statistics import mean, stdev

HORIZON = 7


def reserve(history: list[int]) -> tuple[float, int]:
    safety = 1.645 * stdev(history) * sqrt(HORIZON)
    return safety, ceil(mean(history) * HORIZON + safety)
