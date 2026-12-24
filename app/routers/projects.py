from fastapi import APIRouter, Request

from app.auth import require
from app.db import rows
from app.services.projects import create, duplicate

router = APIRouter()


def change(op: str, u: int, pr, f) -> str:
    if op == "new":
        return "/?p=" + str(create(u, f["name"][:80]))
    if op == "copy":
        return "/?p=" + str(duplicate(u, pr))
    rows("DELETE FROM projects WHERE id=:p", p=pr.id)
    return "/"


@router.get("/api/projects")
def projects(request: Request):
    return [
        dict(i)
        for i in rows(
            "SELECT id,name,settings FROM projects WHERE uid=:u", u=require(request)
        )
    ]
