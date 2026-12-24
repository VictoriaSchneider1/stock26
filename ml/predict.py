import numpy as np

from .features import F, Q


def quantiles(models: list, frame) -> np.ndarray:
    raw = np.column_stack([m.predict(frame[F]) for m in models])
    return np.sort(raw.clip(min=0), axis=1)


def naive(df) -> np.ndarray:
    return df[[str(a) for a in Q]].values
