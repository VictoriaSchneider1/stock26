from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from app.auth import check_form, login_or_register, require
from app.services.projects import project

from . import calculate, ml, projects

router = APIRouter()


@router.post("/action")
async def action(request: Request):
    s = request.session
    url = "/"
    async with request.form() as f:
        check_form(request, f)
        op = f.get("op")
        try:
            if op in ("login", "register"):
                login_or_register(s, op, f)
            elif op == "exit":
                s.clear()
            else:
                uid = require(request)
                pr = project(uid, int(f["p"])) if op != "new" else None
                if op in ("new", "copy", "delete"):
                    url = projects.change(op, uid, pr, f)
                elif op in ("train", "predict", "solve"):
                    url = f"/?p={pr.id}"
                    if op == "train":
                        rid = await ml.train(request, pr.id, f)
                    else:
                        rid = int(f["rid"])
                        await run_in_threadpool(calculate.apply, pr, rid, op, f)
                    url += f"&rid={rid}"
                else:
                    raise HTTPException(400)
        except (KeyError, TypeError, OverflowError, ValueError) as e:
            s["note"] = (
                str(e)[:170]
                if isinstance(e, ValueError) and any("А" <= x <= "я" for x in str(e))
                else "Проверьте обязательные поля и формат чисел."
            )
    return RedirectResponse(url, 303)
