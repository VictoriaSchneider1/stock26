from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.auth import require
from app.db import rows
from app.services.forecast import fit
from app.services.projects import project

router = APIRouter()


@router.get("/api/projects/{p}/runs")
def versions(request: Request, p: int):
    project(require(request), p)
    return [
        dict(v)
        for v in rows(
            "SELECT id,source,license,digest,metrics,created FROM runs WHERE pid=:p ORDER BY id DESC",
            p=p,
        )
    ]


async def train(request: Request, p: int, f) -> int:
    if request.session["role"] != "Аналитик":
        raise HTTPException(403)
    return await run_in_threadpool(fit, p, f)
