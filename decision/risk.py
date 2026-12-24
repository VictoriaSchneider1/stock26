from math import isfinite


def tail(loss: list[float], p: list[float], alpha: float) -> float:
    """CVaR дискретных потерь с частичным отбором граничного исхода."""
    if not 0 < alpha < 1 or not loss or len(loss) != len(p):
        raise ValueError("Проверьте уровень CVaR и число сценариев.")
    if any(v < 0 or not isfinite(v) for v in p) or abs(sum(p) - 1) > 1e-10:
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
