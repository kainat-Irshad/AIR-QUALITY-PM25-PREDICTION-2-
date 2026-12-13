"""Pick the best model by CV RMSE, test it once, save model, metrics and plots."""
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import sklearn
from sklearn.inspection import permutation_importance

from src.models.common import DROP, MODELS, REPORTS, TARGET, load, metrics


def table(df):
    head = "| name | " + " | ".join(df.columns) + " |\n" + "|---" * (len(df.columns) + 1) + "|\n"
    return head + "\n".join(
        f"| {i} | " + " | ".join(f"{v:.3f}" for v in row) + " |"
        for i, row in zip(df.index, df.values))


def main():
    train, test = load("train.csv"), load("test.csv")
    cv = {n: json.loads((REPORTS / f"cv_{n}.json").read_text())
          for n in ["linear", "forest", "boosting"]}
    best = min(cv, key=lambda n: cv[n]["cv_rmse"])  # chosen WITHOUT the test set
    model = joblib.load(MODELS / "candidates" / f"{best}.joblib")

    X_test, y_test = test.drop(columns=DROP), test[TARGET]
    pred = model.predict(X_test)
    # Baseline: next hour = current hour
    base = test["pm2_5"].fillna(test["pm2_5_prev_1h"]).fillna(train["pm2_5"].median())
    result = pd.DataFrame({"baseline": metrics(y_test, base),
                           best: metrics(y_test, pred)}).T
    test = test.assign(prediction=pred)

    # Save the last 7 days per city for the dashboard's "Actual vs Predicted" chart
    REPORTS.mkdir(exist_ok=True)
    (test.sort_values(["city", "timestamp"])
         .groupby("city").tail(24 * 7)
         .assign(actual=lambda d: d[TARGET], predicted=lambda d: d["prediction"])
         [["city", "timestamp", "actual", "predicted"]]
         .to_csv(REPORTS / "test_predictions.csv", index=False))

    per_city = pd.DataFrame({c: metrics(g[TARGET], g["prediction"])
                             for c, g in test.groupby("city")}).T

    week = test[test["city"] == "Lahore"].tail(24 * 7)
    plt.figure(figsize=(12, 4))
    plt.plot(week["timestamp"], week[TARGET], label="Actual")
    plt.plot(week["timestamp"], week["prediction"], label="Predicted")
    plt.title("Lahore: last 7 days of test data")
    plt.ylabel("PM2.5 (µg/m³)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORTS / "actual_vs_predicted.png", dpi=150)
    plt.close()

    sample = X_test.sample(3000, random_state=42)
    imp = permutation_importance(model, sample, y_test.loc[sample.index], n_repeats=5,
                                 scoring="neg_root_mean_squared_error", random_state=42)
    importance = pd.Series(imp.importances_mean, index=sample.columns).sort_values()
    importance.tail(10).plot.barh(figsize=(8, 5))
    plt.title("Permutation importance (increase in RMSE)")
    plt.tight_layout()
    plt.savefig(REPORTS / "feature_importance.png", dpi=150)
    plt.close()

    MODELS.mkdir(exist_ok=True)
    joblib.dump(model, MODELS / "best_model.joblib", compress=3)
    info = {"model": best, "target": TARGET, "unit": "µg/m³",
            "features": list(X_test.columns), "best_params": cv[best]["best_params"],
            "cv_rmse": {n: cv[n]["cv_rmse"] for n in cv},
            "test_metrics": result.loc[best].to_dict(),
            "baseline_metrics": result.loc["baseline"].to_dict(),
            "sklearn_version": sklearn.__version__,
            "disclaimer": "Model estimate, not an official AQI or health warning."}
    (REPORTS / "model_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    cv_table = pd.DataFrame({n: {"CV RMSE": cv[n]["cv_rmse"]} for n in cv}).T
    params = "\n".join(f"- {n}: searched {cv[n]['search_space']}, best {cv[n]['best_params']}"
                       for n in cv)
    (REPORTS / "model_report.md").write_text(
        f"# Model evaluation\n\nSelected by cross-validation: **{best}**\n\n"
        f"## Cross-validation (TimeSeriesSplit, 3 folds)\n\n{table(cv_table)}\n\n"
        f"## GridSearchCV\n\n{params}\n\n## Test set\n\n{table(result)}\n\n"
        f"## Test per city\n\n{table(per_city)}\n\n"
        "## Metrics\n\n- MAE: average size of the error, in µg/m³\n"
        "- MSE: average squared error, punishes big misses\n"
        "- RMSE: square root of MSE, back in µg/m³\n"
        "- R2: share of the variation explained (1 is perfect)\n\n"
        "![Actual vs predicted](actual_vs_predicted.png)\n\n"
        "![Feature importance](feature_importance.png)\n", encoding="utf-8")
    print(cv_table.round(3), result.round(3), per_city.round(3), importance.tail(5), sep="\n\n")


if __name__ == "__main__":
    main()