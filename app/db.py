import json

from sqlalchemy import create_engine, text

from .config import DATABASE_URL

db = create_engine(DATABASE_URL, pool_pre_ping=True)


def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False)


def rows(sql, **kw):
    with db.begin() as c:
        r = c.execute(text(sql), kw)
        return r.mappings().all() if r.returns_rows else []
