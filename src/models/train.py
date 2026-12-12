"""Tune three models with time-aware cross-validation.

python -m src.models.train            # all models
python -m src.models.train forest     # one model: linear | forest | boosting
"""
import json
import sys

import joblib
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV

from ml.pipeline import build_model_pipeline
from src.models.common import DROP, MODELS, REPORTS, TARGET, load, time_splits

SEARCH = {
    "linear": (LinearRegression(), {"model__fit_intercept": [True]}),
    "forest": (RandomForestRegressor(n_estimators=50, max_samples=0.5, random_state=42),
               {"model__max_depth": [12, 18], "model__min_samples_leaf": [5, 20]}),
    "boosting": (GradientBoostingRegressor(subsample=0.5, random_state=42),
                 {"model__n_estimators": [100, 200], "model__max_depth": [3]}),
}


def main(names):
    train = load("train.csv")
    X, y = train.drop(columns=DROP), train[TARGET]
    cv = time_splits(train)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (MODELS / "candidates").mkdir(parents=True, exist_ok=True)

    for name in names:
        model, grid = SEARCH[name]
        search = GridSearchCV(build_model_pipeline(X, model), grid, cv=cv,
                              scoring="neg_root_mean_squared_error",
                              n_jobs=-1, verbose=1)
        search.fit(X, y)  # refits the best setting on all training rows
        result = {"cv_rmse": float(-search.best_score_),
                  "best_params": search.best_params_, "search_space": grid}
        (REPORTS / f"cv_{name}.json").write_text(json.dumps(result, indent=2))
        joblib.dump(search.best_estimator_, MODELS / "candidates" / f"{name}.joblib",
                    compress=3)
        print(name, result["cv_rmse"], result["best_params"])


if __name__ == "__main__":
    main(sys.argv[1:] or list(SEARCH))
