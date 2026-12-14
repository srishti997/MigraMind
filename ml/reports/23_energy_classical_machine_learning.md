# Classical one-step appliance energy forecasting

## Objective and attribution
Predict energy in Wh ten minutes after cutoff from observations assumed available at cutoff. Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. This is energy research and does not establish clinical migraine forecasting accuracy.

## Method
Notebook 21's 24 features and fixed chronological partitions were reproduced. Train fits used all 13,796 training examples; training metrics use the seasonal-covered subset and validation metrics use the same seasonal-covered validation subset for all methods. Seasonal naive uses target time minus 24 hours; persistence uses the current cutoff reading. StandardScaler is fitted in Ridge/Lasso training pipelines; trees are unscaled. The test set is reserved and was not scored.

MAE is mean absolute error; MSE is mean squared error; RMSE is its square root; R? is 1-SSE/SST; signed error is mean(prediction-actual). Improvement is relative to validation persistence MAE. Times are machine-dependent seconds.

## Results
Seasonal coverage: 13670/13796 training and 2959/2959 validation examples. Best initial validation MAE: RandomForest; strongest naive baseline: Persistence.

| model | train_MAE | train_MSE | train_RMSE | train_R2 | train_signed_error | train_negative_predictions | val_MAE | val_MSE | val_RMSE | val_R2 | val_signed_error | val_negative_predictions | val_improvement_pct | fit_seconds | val_inference_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RandomForest | 20.7570 | 1938.3808 | 44.0270 | 0.8301 | 0.3624 | 0.0000 | 26.1323 | 3283.8896 | 57.3052 | 0.6141 | 3.4782 | 0.0000 | 0.1220 | 1.1569 | 0.0140 |
| Persistence | 30.7623 | 5475.3475 | 73.9956 | 0.5200 | -0.0044 | 0.0000 | 26.1642 | 4414.2616 | 66.4399 | 0.4813 | 0.0203 | 0.0000 | 0.0000 | 0.0000 | 0.0001 |
| GradientBoosting | 27.6656 | 3538.8946 | 59.4886 | 0.6898 | 0.0073 | 0.0000 | 26.2785 | 3375.7580 | 58.1013 | 0.6034 | 2.1243 | 0.0000 | -0.4368 | 2.3830 | 0.0039 |
| DecisionTree | 26.8254 | 3344.2106 | 57.8291 | 0.7068 | 0.0175 | 0.0000 | 26.5676 | 3645.2028 | 60.3755 | 0.5717 | 1.9160 | 0.0000 | -1.5417 | 0.0647 | 0.0009 |
| Lasso | 31.0631 | 4449.0349 | 66.7011 | 0.6100 | -0.0300 | 2.0000 | 27.3751 | 3615.3646 | 60.1279 | 0.5752 | 1.2857 | 0.0000 | -4.6279 | 3.9589 | 0.0014 |
| Ridge | 31.1341 | 4440.7662 | 66.6391 | 0.6107 | -0.0197 | 3.0000 | 27.5542 | 3629.3502 | 60.2441 | 0.5736 | 1.3570 | 0.0000 | -5.3125 | 0.0172 | 0.0013 |
| LinearRegression | 31.1355 | 4440.7684 | 66.6391 | 0.6107 | -0.0196 | 3.0000 | 27.5565 | 3630.2117 | 60.2512 | 0.5735 | 1.3568 | 0.0000 | -5.3214 | 0.0149 | 0.0012 |
| Seasonal naive 24h | 68.0146 | 18067.7396 | 134.4163 | -0.5839 | -0.1229 | 0.0000 | 53.3153 | 13316.2555 | 115.3961 | -0.5647 | 0.7300 | 0.0000 | -103.7716 | 0.0000 | 0.0007 |
| Historical mean | 64.1838 | 11407.3206 | 106.8051 | -0.0000 | 0.0088 | 0.0000 | 53.9553 | 8538.9326 | 92.4063 | -0.0033 | 5.3146 | 0.0000 | -106.2176 | 0.0002 | 0.0000 |

## Configuration and interpretation
- LinearRegression: `LinearRegression()`
- Ridge: `Pipeline(steps=[('standardscaler', StandardScaler()), ('ridge', Ridge())])`
- Lasso: `Pipeline(steps=[('standardscaler', StandardScaler()),
                ('lasso', Lasso(alpha=0.1, max_iter=30000))])`
- DecisionTree: `DecisionTreeRegressor(max_depth=8, min_samples_leaf=10, random_state=42)`
- RandomForest: `RandomForestRegressor(max_depth=12, min_samples_leaf=4, n_estimators=40,
                      n_jobs=2, random_state=42)`
- GradientBoosting: `GradientBoostingRegressor(random_state=42)`

The notebook contains MAE/RMSE charts, a fixed first-seven-day validation window, residual and scatter plots, training/validation comparisons, coefficients, decision-tree complexity and ensemble feature importances. Correlated features complicate attribution; impurity importance is not causal. Positive train-to-validation gaps can indicate overfitting but do not prove its cause. Compare training-only and validation results before selecting candidates for modest future tuning.

## Limitations and reproducibility
The reading at t is assumed available at cutoff t; this is not independently verified. This is rolling one-step evaluation, not recursive multi-step forecasting. One historical home, naive timestamps and weather interpolation limit generalization. Validation has been inspected and may be overfit by further selection; the test remains held out. No model artifacts were saved.

Versions: {"python": "3.12.10", "sklearn": "1.10.0", "pandas": "3.1.2", "numpy": "2.5.5"}

## Pre-commit correction

Notebooks 21, 22 and 23 replaced the deprecated `DatetimeIndex.dayofweek` property with the equivalent `day_of_week` property, and their stored deprecation warnings were removed. Existing research outputs and execution counts were preserved; the full notebooks were not re-executed for this correction.
