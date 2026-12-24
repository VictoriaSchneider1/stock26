from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .config import HTTPS, SECRET_KEY, STATIC
from .routers import calculate, forms, ml, pages, projects

app = FastAPI(title="Контур запаса", version="3")
app.add_middleware(
    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax", https_only=HTTPS
)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
for module in (pages, projects, ml, calculate, forms):
    app.include_router(module.router)
