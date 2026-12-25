from fastapi import APIRouter, HTTPException, Request

from app.auth import require
from app.schemas import Snapshot
from app.services.calculation import calculate, current, parameters, parse, store
from app.services.forecast import predict
from app.services.projects import project, run_for
from app.services.reports import export_result

router = APIRouter()


def apply(pr, rid: int, op: str, f):
    run = run_for(pr.id, rid)
    if op == "predict":
        a = current(pr, run)
        a["q"] = predict(run)
        opts = {**pr.settings, "rid": rid, "args": a}
    else:
        opts = parse(f, rid)
    return store(pr, run, opts, f.get("name", pr.name)[:80])


@router.get("/api/result/{p}")
def result(request: Request, p: int, rid: int):
    pr = project(require(request), p)
    run = run_for(p, rid)
    a = current(pr, run)
    return {"model": run.metrics, "inputs": a, "output": calculate(run.metrics, a)}


@router.get("/report/{p}")
def export(request: Request, p: int, rid: int):
    require(request)
    if request.session.get("role") == "Эксперт":
        raise HTTPException(403, "Итоговый отчёт доступен аналитику и ЛПР.")
    return export_result(result(request, p, rid), rid)


@router.post("/api/sync")
def sync(request: Request, x: Snapshot):
    if request.headers.get("X-Stock") != "sync" or require(request) != x.uid:
        raise HTTPException(403)
    pr = project(x.uid, x.p)
    run = run_for(x.p, x.rid)
    defaults = parameters(run.metrics)
    if set(x.args) - set(defaults) or not {
        "orders",
        "q",
        "stock",
        "hold",
        "short",
        "alpha",
        "w",
    } <= set(x.args):
        raise HTTPException(422)
    try:
        res = store(
            pr,
            run,
            {**pr.settings, "args": {**defaults, **x.args}, "rid": x.rid},
            pr.name,
        )
    except (ValueError, TypeError, KeyError, OverflowError):
        raise HTTPException(422)
    return {"order": res["choice"]}
