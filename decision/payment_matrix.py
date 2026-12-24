def costs(
    q: list, orders: list, stock: int, hold: float, short: float
) -> list[list[float]]:
    """Строка — поставка, столбец — сценарий спроса."""
    return [
        [hold * max(0, stock + a - d) + short * max(0, d - stock - a) for d in q]
        for a in orders
    ]
