import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, Request

from .db import rows
from .services.projects import create

ph = PasswordHasher()


def require(r: Request) -> int:
    if not r.session.get("uid"):
        raise HTTPException(401, "Войдите в систему")
    return r.session["uid"]


def check_form(request: Request, f):
    if not request.session.get("csrf") or not secrets.compare_digest(
        request.session["csrf"], f.get("csrf", "")
    ):
        raise HTTPException(403)


def login_or_register(s, op, f):
    if op == "register" and f.get("role") not in ("Аналитик", "Эксперт", "ЛПР"):
        raise ValueError("Выберите роль.")
    login = f["login"].strip()[:50]
    pw = f["password"]
    us = rows("SELECT * FROM users WHERE login=:l", l=login)
    if op == "register":
        if us or len(login) < 3 or len(pw) < 8:
            raise ValueError("Имя занято или слишком короткое. Пароль от 8 символов.")
        us = rows(
            "INSERT INTO users(login,pw,role) VALUES(:l,:h,:r) RETURNING *",
            l=login,
            h=ph.hash(pw),
            r=f["role"],
        )
        create(us[0].id, "Компьютерные аксессуары")
    try:
        if not us or not ph.verify(us[0].pw, pw):
            raise ValueError("Проверьте имя и пароль.")
    except VerifyMismatchError as exc:
        raise ValueError("Проверьте имя и пароль.") from exc
    s.clear()
    s.update(uid=us[0].id, login=login, role=us[0].role)
