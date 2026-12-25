import secrets

from fastapi import APIRouter, Request
from fastapi.responses import Response
from fastapi.templating import Jinja2Templates

from app.config import STATIC, TEMPLATES
from app.db import rows
from app.models import RunSummary
from app.services.calculation import calculate, current
from app.services.panels import panels
from app.services.projects import project
from decision.weights import influence

tpl = Jinja2Templates(directory=TEMPLATES)
router = APIRouter()


@router.get("/sw.js")
def worker():
    return Response(
        (STATIC / "sw.js").read_bytes(),
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )


@router.get("/")
def home(request: Request, p: int = 0, rid: int = 0):
    s = request.session
    ctx = {
        "csrf": s.setdefault("csrf", secrets.token_urlsafe()),
        "error": s.pop("note", None),
    }
    if s.get("uid"):
        ps = rows("SELECT * FROM projects WHERE uid=:u ORDER BY id", u=s["uid"])
        ctx["ps"] = ps
        if ps:
            pr = project(s["uid"], p or ps[0]["id"])
            runs = rows(
                "SELECT id,source,metrics,created FROM runs WHERE pid=:p ORDER BY id DESC",
                p=pr.id,
            )
            runs = [RunSummary(**row) for row in runs]
            selected = rid or pr.settings.get("rid")
            run = next((i for i in runs if i.id == selected), runs[0])
            m = run.metrics
            params = current(pr, run)
            opts = pr.settings

            result = calculate(m, params)
            ctx.update(
                **panels(opts, result, m),
                pr=pr,
                runs=runs,
                run=run,
                m=m,
                o=opts,
                a=params,
                result=result,
                network=influence(params["influences"]),
            )
    return tpl.TemplateResponse(
        request=request,
        name="index.html",
        context=ctx,
        headers={"Cache-Control": "no-store"},
    )
