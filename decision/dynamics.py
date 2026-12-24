def dynamic(series: list[int], delay: int, target: int) -> list[list[int]]:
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
