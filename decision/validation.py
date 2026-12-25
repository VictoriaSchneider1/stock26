def validate(q, orders, history, stock, hold, short, alpha, w, n) -> None:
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
    if any(v != int(v) for v in [*q, *orders, stock, *history]):
        raise ValueError("Используйте целые количества товара.")
    if not (0 < alpha < 1 and 0 <= w <= 1 and min(short, hold) > 0):
        raise ValueError("Проверьте уровень риска, вес и ставки.")
