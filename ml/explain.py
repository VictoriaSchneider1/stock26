from catboost import Pool

from .features import F


def shap(models: list, df):
    pool = Pool(models[1][0].transform(df[F]))
    return models[1][1].get_feature_importance(pool, type="ShapValues", thread_count=2)
