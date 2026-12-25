import pandas as pd
from fastapi import HTTPException

from app.config import DEFAULT, LICENSE, ROOT, SOURCE
from app.db import dump, rows
from ml.preprocessing import summary
from ml.registry import STORE


def project(uid: int, p: int):
    z = rows("SELECT * FROM projects WHERE uid=:u AND id=:p", u=uid, p=p)
    if not z:
        raise HTTPException(404, "Проект недоступен")
    return z[0]


def addrun(pid, d, out, src, lic, artifact=None):
    out = {**out, "quality": summary(d)}
    return rows(
        """INSERT INTO runs(pid,source,license,dataset,digest,metrics,artifact) VALUES
      (:p,:s,:l,CAST(:d AS jsonb),:h,CAST(:m AS jsonb),:a) RETURNING id""",
        p=pid,
        s=src,
        l=lic,
        d=d.to_json(orient="records", date_format="iso"),
        h=out["version"],
        m=dump(out),
        a=artifact,
    )[0]["id"]


def create(uid, name, opts=None):
    name = name.strip()
    if not name:
        raise ValueError("Укажите название проекта.")
    pid = rows(
        "INSERT INTO projects(uid,name,settings) VALUES(:u,:n,CAST(:o AS jsonb)) RETURNING id",
        u=uid,
        n=name,
        o=dump(opts or {}),
    )[0]["id"]
    addrun(
        pid,
        pd.read_csv(ROOT / "data/sales.csv"),
        DEFAULT,
        SOURCE,
        LICENSE,
        "quantiles.joblib" if (STORE / "quantiles.joblib").exists() else None,
    )
    return pid


def duplicate(u, pr):
    p = pr.id
    new = create(u, pr.name[:72] + " • копия")
    rows("DELETE FROM runs WHERE pid=:p", p=new)
    mapping = {}
    for rr in rows("SELECT * FROM runs WHERE pid=:p ORDER BY id", p=p):
        mapping[rr.id] = addrun(
            new,
            pd.DataFrame(rr.dataset),
            rr.metrics,
            rr.source,
            rr.license,
            rr.artifact,
        )
    cfg = pr.settings.copy()
    if cfg:
        cfg["rid"] = mapping[cfg["rid"]]
    rows(
        "UPDATE projects SET settings=CAST(:o AS jsonb) WHERE id=:p", o=dump(cfg), p=new
    )

    return new


def run_for(p: int, rid: int):
    r = rows("SELECT * FROM runs WHERE id=:r AND pid=:p", p=p, r=rid)
    if not r:
        raise HTTPException(404)
    return r[0]
