import itertools
from random import Random

SEED = 26
LEVELS = (0.1, 0.5, 0.9)
# Границы задаются серединами соседних вероятностных уровней.
left, right = (round((x + y) / 2, 8) for x, y in itertools.pairwise(LEVELS))
MASS = (left, round(right - left, 8), round(1 - right, 8))


def sample(rng: Random) -> list[float]:
    draw = [rng.gammavariate(40 * v, 1) for v in MASS]
    total = sum(draw)
    return [v / total for v in draw]
