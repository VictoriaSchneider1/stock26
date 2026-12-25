from sqlalchemy import text

from app.db import db, dump, rows
from decision import solve
from decision.structure import expert_weight

from . import panels
from .forecast import read_file


def parameters(m: dict) -> dict:
    return {
        "q": [round(t) for t in m["quantiles"]],
        "orders": [60, 80, 100, 120, 140],
        "stock": 20,
        "hold": 40,
        "short": 160,
        "alpha": 0.8,
        "w": 0.5,
        "scheme": "combined",
        "ratio": 1,
        "influences": [2, 1],
        "criteria": [],
    }


def current(pr, run):
    a = parameters(run.metrics)
    if pr.settings.get("rid") == run.id:
        a.update(pr.settings["args"])
    else:
        # Вернуть сценарий выбранного запуска, не смешивая ручные квантили моделей.
        saved = rows(
            "SELECT inputs FROM decisions WHERE rid=:r ORDER BY id DESC LIMIT 1",
            r=run.id,
        )
        if saved:
            a.update(saved[0].inputs)
        elif pr.settings.get("args"):
            a.update({k: v for k, v in pr.settings["args"].items() if k != "q"})
    return a


def integer(x):
    v = float(x)
    if not v.is_integer():
        raise ValueError("Количество товара должно быть целым.")
    return int(v)


def parse(f, rid: int):
    args = {k: float(f[k]) for k in ["hold", "short", "alpha", "w"]}
    args.update(
        stock=integer(f["stock"]),
        q=[integer(f[k]) for k in ["q10", "q50", "q90"]],
        scheme=f.get("scheme", "combined"),
        ratio=int(f.get("ratio", 1)),
        influences=[int(f.get("ab", 2)), int(f.get("ba", 1))],
    )
    file = f.get("alternatives")
    table = None
    if file and file.filename:
        table = read_file(file)
        if "order" not in table:
            raise ValueError("Требуется колонка order.")
        orders = list(map(integer, table["order"]))
    else:
        orders = list(map(integer, f["orders"].replace(",", " ").split()))
    args["orders"] = orders
    criteria = []
    for i in range(13):

        def field(k, i=i):
            return f.get(f"{k}_{i}", "").strip()

        if not field("label"):
            continue
        name = field("label")
        vals = (
            list(table[name])
            if table is not None and name in table.columns
            else field("scores").split()
        )
        criteria.append(
            {
                "name": name,
                "unit": field("unit"),
                "direction": field("direction"),
                "scale": field("scale"),
                "source": field("source"),
                "weight": float(field("weight")),
                "orders": orders,
                "values": list(map(float, vals)),
            }
        )
    args["criteria"] = criteria
    opts = {
        "rid": rid,
        "args": args,
        "goal": f.get("goal", ""),
        "people": f.get("people", ""),
        "cat": f.get("cat", ""),
        "opinions": f.get("opinions", "").strip(),
    }
    if opts["opinions"]:
        args["w"] = expert_weight(opts["people"], opts["opinions"])
    return panels.details(f, opts)


def calculate(m: dict, args: dict):
    res = solve(history=m["last56"], **args)
    res["adjusted"] = args["q"] != parameters(m)["q"]
    return res


def store(pr, run, opts, name: str) -> dict:
    name = name.strip()
    if not name:
        raise ValueError("Укажите название проекта.")
    args = opts["args"]
    res = calculate(run.metrics, args)
    with db.begin() as conn:
        conn.execute(
            text("UPDATE projects SET name=:n,settings=CAST(:o AS jsonb) WHERE id=:p"),
            {"n": name, "o": dump(opts), "p": pr.id},
        )
        conn.execute(
            text(
                "INSERT INTO decisions(rid,inputs,results) VALUES(:r,CAST(:a AS jsonb),CAST(:x AS jsonb))"
            ),
            {"r": run.id, "a": dump(args), "x": dump(res)},
        )
    return res
