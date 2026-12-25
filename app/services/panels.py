from statistics import mean

from decision import dynamic
from decision.structure import people, stakeholder_rows


def panels(opts, result, m):
    z = []
    for delay in [3, 7, 10]:
        path = dynamic(m["last56"], delay, opts.get("target", 140))
        z.append(
            [
                delay,
                sum(i[4] for i in path),
                round(mean(i[3] for i in path), 2),
                [i[3] for i in path],
            ]
        )
    scores = []
    for r in result["rows"]:
        scores.append(
            [
                r["order"],
                1 + sum(i["cvar"] < r["cvar"] for i in result["rows"]),
                1 + sum(i["regret"] < r["regret"] for i in result["rows"]),
                r["ranks"],
            ]
        )
    return {
        "actors": stakeholder_rows(opts.get("people", people)),
        "points": z,
        "ranks": scores,
        "people": people,
    }


def details(f, opts):
    stakeholder_rows(opts["people"])
    target = int(f.get("target", "140"))
    if not 1 <= target <= 10**6:
        raise ValueError("Целевой запас должен быть от 1 до 1 000 000.")
    opts["target"] = target
    opts["root"] = f.get("root", "")
    return opts
