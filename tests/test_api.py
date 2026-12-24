import os
import re
import secrets

import pytest
from fastapi.testclient import TestClient

if os.getenv("TEST_DB") != "1":
    pytest.skip(
        "Только на отдельной тестовой базе с TEST_DB=1", allow_module_level=True
    )
from app.db import rows
from app.main import app


def csrf(c):
    html = c.get("/").text
    return re.search('name=csrf value="([^"]+)"', html)[1]


def signup(c, role="Аналитик"):
    login = secrets.token_hex(8)
    c.post(
        "/action",
        data=dict(
            op="register",
            csrf=csrf(c),
            role=role,
            login=login,
            password=secrets.token_hex(8),
        ),
    )
    p = c.get("/api/projects").json()[0]["id"]
    return p, rows("SELECT id FROM runs WHERE pid=:p", p=p)[0].id


def test_access():
    a, b = TestClient(app), TestClient(app)
    p, r = signup(a)
    assert b.get("/api/projects").status_code == 401
    signup(b)
    assert b.get(f"/api/result/{p}?rid={r}").status_code == 404
    assert a.post("/action", data={"op": "delete", "p": p}).status_code == 403


def test_export():
    a = TestClient(app)
    p, r = signup(a)
    assert a.get(f"/report/{p}?rid={r}").content[:2] == b"PK"
    assert a.get(f"/api/result/{p}?rid={r}").json()["output"]["choice"] == 120


def test_roles():
    a = TestClient(app)
    p, r = signup(a, "Эксперт")
    assert (
        a.post("/action", data=dict(op="train", csrf=csrf(a), p=p)).status_code == 403
    )


def test_run():
    a = TestClient(app)
    p, r = signup(a)
    for op in ["train", "predict", "copy"]:
        resp = a.post(
            "/action", data=dict(op=op, csrf=csrf(a), p=p, rid=r, iterations=50)
        )
        assert resp.status_code == 200
    assert len(a.get("/api/projects").json()) == 2
    assert len(rows("select id from runs where pid=:p", p=p)) == 2


def test_excel():
    import io

    import pandas as pd

    a = TestClient(app)
    p, r = signup(a)
    f = dict(
        op="solve",
        csrf=csrf(a),
        p=p,
        rid=r,
        stock=17,
        hold=40,
        short=160,
        alpha=0.8,
        w=0.5,
        q10=80,
        q50=120,
        q90=150,
        label_0="Масса",
        unit_0="кг",
        direction_0="min",
        source_0="ввод",
        scale_0="отношений",
        weight_0=0.1,
    )
    b = io.BytesIO()
    pd.DataFrame({"order": [60, 100, 140], "Масса": [1, 3, 5]}).to_excel(b, index=False)
    a.post("/action", data=f, files={"alternatives": ("table.xlsx", b.getvalue())})

    def data():
        return a.get(f"/api/result/{p}?rid={r}").json()

    x = data()
    assert x["inputs"]["orders"] == [60, 100, 140] and x["inputs"]["criteria"][0][
        "values"
    ] == [1, 3, 5]
    assert x["output"]["adjusted"]
    a.post("/action", data=dict(f, orders="60.0 100 140", scores_0="1 4 5"))
    assert data()["inputs"]["criteria"][0]["values"] == [1, 4, 5]
    a.post("/action", data=dict(f, op="predict"))
    assert data()["inputs"]["stock"] == 17 and not data()["output"]["adjusted"]


def test_versions():
    a = TestClient(app)
    p, r = signup(a)
    v = a.get(f"/api/projects/{p}/runs").json()[0]
    assert v["metrics"]["quality"]["zeros"] == 20 and v["id"] == r
