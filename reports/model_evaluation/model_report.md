# Model evaluation

Selected by cross-validation: **linear**

## Cross-validation (TimeSeriesSplit, 3 folds)

| name | CV RMSE |
|---|---|
| linear | 5.525 |
| forest | 5.567 |
| boosting | 6.087 |

## GridSearchCV

- linear: searched {'model__fit_intercept': [True]}, best {'model__fit_intercept': True}
- forest: searched {'model__max_depth': [12, 18], 'model__min_samples_leaf': [5, 20]}, best {'model__max_depth': 18, 'model__min_samples_leaf': 5}
- boosting: searched {'model__n_estimators': [100, 200], 'model__max_depth': [3]}, best {'model__max_depth': 3, 'model__n_estimators': 200}

## Test set

| name | MAE | MSE | RMSE | R2 |
|---|---|---|---|---|
| baseline | 4.420 | 51.863 | 7.202 | 0.952 |
| linear | 3.348 | 33.096 | 5.753 | 0.970 |

## Test per city

| name | MAE | MSE | RMSE | R2 |
|---|---|---|---|---|
| Islamabad | 3.073 | 23.744 | 4.873 | 0.940 |
| Karachi | 1.829 | 8.180 | 2.860 | 0.934 |
| Lahore | 4.415 | 60.427 | 7.773 | 0.968 |
| Rawalpindi | 3.123 | 24.161 | 4.915 | 0.939 |
| Sialkot | 4.299 | 48.968 | 6.998 | 0.968 |

## Metrics

- MAE: average size of the error, in µg/m³
- MSE: average squared error, punishes big misses
- RMSE: square root of MSE, back in µg/m³
- R2: share of the variation explained (1 is perfect)

![Actual vs predicted](actual_vs_predicted.png)

![Feature importance](feature_importance.png)
