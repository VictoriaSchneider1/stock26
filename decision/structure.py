def stakeholder_rows(notes):
    roles = [
        "Без атрибутов",
        "Требующий",
        "Дискреционный",
        "Зависимый",
        "Латентный носитель власти",
        "Опасный",
        "Доминирующий",
        "Определяющий",
    ]
    result = []
    for line in notes.replace(",", "\n").splitlines():
        if not line.strip():
            continue
        v = line.strip().rsplit(maxsplit=1)
        if len(v) != 2 or v[-1] not in [
            f"{i // 4}/{i // 2 % 2}/{i % 2}" for i in range(8)
        ]:
            raise ValueError(
                "Участник указывается в формате «Директор 1/1/1». По одному на строку."
            )
        code = int(v[1].replace("/", ""), 2)
        result.append([v[0], v[1], roles[code], v[1].count("1")])
    denom = max(1, sum(r[3] for r in result))
    return [r[:3] + [round(100 * r[3] / denom, 1)] for r in result]


people = "Директор 1/1/1, Закупщик 1/1/0, Покупатель 0/1/1, Кладовщик 0/1/0, Поставщик 1/1/0, Аналитик 0/1/0"


def expert_weight(notes: str, opinions: str) -> float:
    rows = stakeholder_rows(notes)
    scores = list(map(float, opinions.split()))
    powers = [r[1].count("1") for r in rows]
    if (
        not sum(powers)
        or len(scores) != len(rows)
        or any(not 0 <= x <= 1 for x in scores)
    ):
        raise ValueError(
            "Введите по одному весу риска от 0 до 1 на участника с учётом порядка реестра."
        )
    return sum(v * p for v, p in zip(scores, powers)) / sum(powers)
