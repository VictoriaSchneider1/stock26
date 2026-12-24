"""Выдать права в отдельной учебной базе после миграции."""

import os

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from sqlalchemy.engine import make_url


def provision():
    load_dotenv()
    if os.getenv("WEB_ROLE") != "stock26_web":
        print("WEB_ROLE не задана. Локальный режим с ролью из DATABASE_URL.")
        return
    url = make_url(os.environ["DATABASE_URL"])
    password = os.environ["WEB_PASSWORD"]
    if not password or password == "WEB_SECRET":
        raise ValueError("Задайте WEB_PASSWORD.")
    with psycopg.connect(
        url.set(drivername="postgresql").render_as_string(hide_password=False)
    ) as c:
        row = c.execute(
            "SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls FROM pg_roles WHERE rolname='stock26_web'"
        ).fetchone()
        if row is None:
            if os.getenv("INIT_WEB_ROLE") != "1":
                raise ValueError(
                    "Создайте stock26_web с LOGIN и паролем WEB_PASSWORD по README."
                )
            c.execute(
                sql.SQL("CREATE ROLE stock26_web LOGIN PASSWORD {}").format(
                    sql.Literal(password)
                )
            )
        elif any(row) or url.username == "stock26_web":
            raise ValueError(
                "Используйте отдельную роль stock26_web без административных прав."
            )
        for statement in [
            "GRANT USAGE ON SCHEMA public TO stock26_web",
            "GRANT SELECT, INSERT ON users, projects, runs, decisions TO stock26_web",
            "GRANT UPDATE (settings, name) ON projects TO stock26_web",
            "GRANT DELETE ON projects, runs TO stock26_web",
            "GRANT USAGE ON SEQUENCE users_id_seq, projects_id_seq, runs_id_seq, decisions_id_seq TO stock26_web",
        ]:
            c.execute(statement)
    print("Роль приложения stock26_web подготовлена.")


if __name__ == "__main__":
    provision()
