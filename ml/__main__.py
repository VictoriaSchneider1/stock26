import json
from pathlib import Path

import joblib
import pandas as pd

from .train import train

if __name__ == "__main__":
    data = pd.read_csv("data/sales.csv")
    out, models, pred = train(data)
    Path("models_store").mkdir(exist_ok=True)
    joblib.dump(models, "models_store/quantiles.joblib")
    Path("data/run.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf8"
    )
    pred.to_csv("data/check.csv", index_label="date")
    print(out)
