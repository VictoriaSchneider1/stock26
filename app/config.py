import json
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
STATIC = ROOT / "app" / "static"
TEMPLATES = ROOT / "app" / "templates"
DATABASE_URL = os.environ["DATABASE_URL"]
if os.getenv("WEB_ROLE") == "stock26_web":
    DATABASE_URL = make_url(DATABASE_URL).set(
        username="stock26_web", password=os.environ["WEB_PASSWORD"]
    )
SECRET_KEY = os.environ["SECRET_KEY"]
HTTPS = os.getenv("HTTPS") == "1"
DEFAULT = json.loads((ROOT / "data/run.json").read_text(encoding="utf-8"))
SOURCE = "Olist • informatica_acessorios"
LICENSE = "CC BY-NC-SA 4.0"
