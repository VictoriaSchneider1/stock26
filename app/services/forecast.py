import pandas as pd

from app.config import LICENSE, ROOT, SOURCE
from ml import clean, design, train
from ml.predict import quantiles
from ml.registry import STORE, load, save

from .projects import addrun


def read_file(file):
    if file.size > 3000000:
        raise ValueError("Размер файла превышает 3 МБ.")
    suffix = file.filename.lower().split(".")[-1]
    if suffix not in ("xlsx", "csv"):
        raise ValueError("Выберите CSV или XLSX.")
    try:
        return (pd.read_excel if suffix == "xlsx" else pd.read_csv)(file.file)
    except Exception as exc:
        raise ValueError("Файл не прочитан. Проверьте формат и заголовки.") from exc


def fit(p: int, f) -> int:
    file = f.get("data")
    src, lic = SOURCE, LICENSE
    if file and file.filename:
        d = read_file(file)
        src, lic = f["source"].strip(), f["license"].strip()
        if not src or not lic:
            raise ValueError("Заполните источник и лицензию.")
    else:
        d = pd.read_csv(ROOT / "data/sales.csv")
    if not set(["date", "units"]).issubset(d.columns):
        raise ValueError("Требуются колонки date и units.")
    d = clean(d)
    if not d.units.nunique() > 1:
        raise ValueError("Количество не меняется. Нужен ряд с вариацией.")
    it = int(f["iterations"])
    if it not in [50, 100, 150]:
        raise ValueError("Проверьте число итераций.")
    out, models, _ = train(d, it)
    return addrun(p, d, out, src, lic, save(models))


def predict(run):
    if not run.artifact or not (STORE / run.artifact).is_file():
        raise ValueError("Файл модели не найден. Переобучите модель.")
    frame = design(pd.DataFrame(run.dataset)).iloc[[-1]]
    return [round(float(v)) for v in quantiles(load(run.artifact), frame)[0]]
