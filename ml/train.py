import hashlib

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline

from .explain import shap
from .features import LABELS, F, Q, design
from .metrics import scores
from .predict import naive, quantiles
from .preprocessing import clean


def get_model(depth, a, it):
    return Pipeline(
        [
            ("fill", SimpleImputer(strategy="median")),
            (
                "model",
                CatBoostRegressor(
                    loss_function=f"Quantile:alpha={a}",
                    iterations=it,
                    depth=depth,
                    learning_rate=0.055,
                    random_seed=26,
                    thread_count=2,
                    allow_writing_files=False,
                    verbose=False,
                ),
            ),
        ]
    )


def evaluate(train, test, depth, it):
    if train.target.nunique() < 2 or not (train[F].nunique() > 1).any():
        raise ValueError(
            "Недостаточно вариации недельного спроса в обучающем отрезке. Измените ряд."
        )
    models = [get_model(depth, a, it).fit(train[F], train.target) for a in Q]
    return models, quantiles(models, test)


def train(d: pd.DataFrame, it: int = 100) -> tuple[dict, list, pd.DataFrame]:
    raw = clean(d)
    f = design(raw)
    z = f.dropna()
    tr, te = z.iloc[:-90], z.iloc[-84:]
    cv = []
    for i, (t, v) in enumerate(
        TimeSeriesSplit(n_splits=3, test_size=42, gap=6).split(tr)
    ):
        a, b = tr.iloc[t], tr.iloc[v]
        for depth in [0, 3, 5]:
            pred = naive(b) if not depth else evaluate(a, b, depth, it)[1]
            cv.append(
                dict(
                    fold=i + 1,
                    depth=depth,
                    end=str(a.index[-1].date()),
                    start=str(b.index[0].date()),
                    **scores(b.target, pred),
                )
            )
    by = pd.DataFrame(cv).groupby("depth").loss.mean()
    depth = int(by.loc[[3, 5]].idxmin())
    models, pr = evaluate(tr, te, depth, it)
    nxt = f.iloc[[-1]]
    q = quantiles(models, nxt)[0].tolist()
    local = shap(models, nxt)[0]
    pred = te[["target"]].copy()
    pred[["q10", "q50", "q90"]] = pr
    pred["baseline"] = naive(te)[:, 1]
    out = {
        "version": hashlib.sha256(
            raw.to_csv(index=False, lineterminator="\n").encode()
        ).hexdigest(),
        "depth": depth,
        "iterations": it,
        "seed": 26,
        "n": len(raw),
        "train": len(tr),
        "start": str(tr.index[0].date()),
        "end": str(tr.index[-1].date()),
        "test_from": str(te.index[0].date()),
        "test_to": str(te.index[-1].date()),
        "forecast": str(nxt.index[0].date()),
        "quantiles": q,
        "baseline": naive(nxt)[0].tolist(),
        "base": scores(te.target, naive(te)),
        "boost": scores(te.target, pr),
        "cv": cv,
        "importance": dict(
            zip(LABELS, np.abs(shap(models, te)[:, :-1]).mean(axis=0).tolist())
        ),
        "shap": dict(zip(LABELS, local[:-1].tolist())),
        "intercept": float(local[-1]),
        "last56": raw.units.tail(56).tolist(),
    }
    return out, models, pred
