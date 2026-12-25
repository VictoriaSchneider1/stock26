import numpy as np
from sklearn.metrics import mean_pinball_loss

from .features import Q


def scores(y, p) -> dict:
    y = np.asarray(y)
    losses = [mean_pinball_loss(y, p[:, i], alpha=a) for i, a in enumerate(Q)]
    e = abs(y - p[:, 1])
    return {
        k: round(float(v), 5)
        for k, v in {
            "mae": e.mean(),
            "rmse": np.sqrt((e**2).mean()),
            "smape": np.mean(200 * e / np.maximum(np.abs(y) + abs(p[:, 1]), 1e-9)),
            "p10": losses[0],
            "p50": losses[1],
            "p90": losses[2],
            "loss": np.mean(losses),
            "cover": ((y >= p[:, 0]) & (y <= p[:, 2])).mean(),
            "width": (p[:, 2] - p[:, 0]).mean(),
        }.items()
    }
