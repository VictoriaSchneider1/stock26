import secrets
from functools import lru_cache
from pathlib import Path

import joblib

STORE = Path(__file__).resolve().parents[1] / "models_store"


def save(models: list) -> str:
    STORE.mkdir(exist_ok=True)
    name = secrets.token_hex(16) + ".joblib"
    joblib.dump(models, STORE / name)
    return name


@lru_cache(maxsize=6)
def load(name: str) -> list:
    if Path(name).name != name or not name.endswith(".joblib"):
        raise ValueError("Некорректное имя модели.")
    return joblib.load(STORE / name)
