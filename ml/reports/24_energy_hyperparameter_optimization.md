# Energy forecasting: temporal hyperparameter optimization

## Objective and provenance
Predict next-10-minute appliance energy in Wh using 24 current, trailing and calendar features, assuming the current interval measurement is available at cutoff. Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. Energy forecasting performance does not establish migraine prediction accuracy.

## Method and leakage controls
The Notebook 21–23 construction and chronological boundaries are reproduced: 13796 training, 2959 validation and 2960 reserved test examples; boundaries 2016-04-16 15:20:00 and 2016-05-07 04:40:00. The test partition was not scored or used for selection. Four expanding windows operate only within original training, with one excluded observation at each boundary. Timestamp assertions verify that each training target precedes the first validation cutoff; all families use identical validation examples. StandardScaler is fitted inside each Ridge/Lasso fold and checked against fold-training means. Random K-fold would mix future and past and ignore temporal dependence.

MAE is mean absolute error; RMSE is the square root of mean squared error. Improvement is 100 × (persistence MAE − model MAE) / persistence MAE. Fold standard deviations are descriptive, not independent confidence intervals: training sets overlap and observations are dependent.

### Fold boundaries
| fold | train_n | validation_n | train_start | train_end | train_target_end | validation_start | validation_end |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2759 | 2759 | 2016-01-11 19:50:00 | 2016-01-30 23:30:00 | 2016-01-30 23:40:00 | 2016-01-30 23:50:00 | 2016-02-19 03:30:00 |
| 2 | 5518 | 2759 | 2016-01-11 19:50:00 | 2016-02-19 03:20:00 | 2016-02-19 03:30:00 | 2016-02-19 03:40:00 | 2016-03-09 07:20:00 |
| 3 | 8277 | 2759 | 2016-01-11 19:50:00 | 2016-03-09 07:10:00 | 2016-03-09 07:20:00 | 2016-03-09 07:30:00 | 2016-03-28 11:10:00 |
| 4 | 11036 | 2759 | 2016-01-11 19:50:00 | 2016-03-28 11:00:00 | 2016-03-28 11:10:00 | 2016-03-28 11:20:00 | 2016-04-16 15:00:00 |

## Search and fold results
Twelve configurations per family were sampled without replacement using seed 42. The search covers regularization, depth, leaf size, feature subsampling, estimator count and boosting learning rate. Forest uses two workers. Lowest mean fold MAE determines each family configuration; incomplete configurations are excluded. Search time: 274.72 seconds.

Selected configurations: `{"DecisionTree": {"max_depth": 6, "max_features": 1.0, "min_samples_leaf": 40}, "GradientBoosting": {"learning_rate": 0.03, "max_depth": 3, "max_features": 1.0, "min_samples_leaf": 5, "n_estimators": 150}, "Lasso": {"alpha": 3}, "RandomForest": {"max_depth": 6, "max_features": 0.7, "min_samples_leaf": 20, "n_estimators": 50}, "Ridge": {"alpha": 123.28467394420659}}`

| model | fold | mae | rmse | improvement_pct |
| --- | --- | --- | --- | --- |
| DecisionTree | 1 | 37.1086 | 72.7570 | -13.8976 |
| DecisionTree | 2 | 31.4067 | 67.0399 | 0.8569 |
| DecisionTree | 3 | 30.7583 | 66.3817 | 0.1622 |
| DecisionTree | 4 | 28.5666 | 66.6620 | -0.7223 |
| GradientBoosting | 1 | 34.2603 | 69.8524 | -5.1554 |
| GradientBoosting | 2 | 30.0795 | 64.8177 | 5.0464 |
| GradientBoosting | 3 | 28.8514 | 63.4126 | 6.3517 |
| GradientBoosting | 4 | 26.5038 | 62.6822 | 6.5508 |
| Lasso | 1 | 31.7613 | 70.2478 | 2.5147 |
| Lasso | 2 | 30.9580 | 67.2435 | 2.2732 |
| Lasso | 3 | 29.7747 | 67.1834 | 3.3549 |
| Lasso | 4 | 27.9451 | 66.4466 | 1.4688 |
| Persistence | 1 | 32.5806 | 76.2545 | 0.0000 |
| Persistence | 2 | 31.6781 | 73.4013 | 0.0000 |
| Persistence | 3 | 30.8083 | 73.0548 | 0.0000 |
| Persistence | 4 | 28.3617 | 72.2348 | 0.0000 |
| RandomForest | 1 | 35.4210 | 70.2813 | -8.7179 |
| RandomForest | 2 | 30.2393 | 65.2758 | 4.5421 |
| RandomForest | 3 | 28.6930 | 63.2291 | 6.8659 |
| RandomForest | 4 | 26.2346 | 62.5304 | 7.4999 |
| Ridge | 1 | 32.1179 | 68.8992 | 1.4204 |
| Ridge | 2 | 31.4969 | 66.2351 | 0.5722 |
| Ridge | 3 | 30.2390 | 66.1392 | 1.8478 |
| Ridge | 4 | 28.0106 | 64.3321 | 1.2382 |

| model | mae_mean | mae_std | rmse_mean | rmse_std | improvement_mean_pct |
| --- | --- | --- | --- | --- | --- |
| DecisionTree | 31.9600 | 3.6411 | 68.2102 | 3.0432 | -3.4002 |
| GradientBoosting | 29.9238 | 3.2494 | 65.1912 | 3.2313 | 3.1984 |
| Lasso | 30.1098 | 1.6578 | 67.7803 | 1.6844 | 2.4029 |
| Persistence | 30.8572 | 1.8142 | 73.7364 | 1.7486 | 0.0000 |
| RandomForest | 30.1470 | 3.8835 | 65.3292 | 3.5009 | 2.5475 |
| Ridge | 30.4661 | 1.8140 | 66.4014 | 1.8813 | 1.2697 |

Warnings or failures: 1.

| index | model | config | fold | kind | message |
| --- | --- | --- | --- | --- | --- |
| 0 | Lasso | 0 | 2 | ConvergenceWarning | Objective did not converge. You might want to increase the number of iterations, check the scale of the features or consider increasing regularisation. Duality gap: 1.773570e+04, tolerance: 7.111e+03 |

## Original validation results
Selected configurations were refit once on complete original training and evaluated on the 2,959 validation examples. Initial values are from Notebook 23 on this same validation partition. Negative predictions are counted without clipping. MAE is primary; RMSE is secondary. Fit and inference times are machine-dependent.

| model | train_mae | mae | rmse | negative | fit_seconds | inference_seconds | initial_mae | initial_rmse | improvement_pct | tuning_delta_mae |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RandomForest | 27.8831 | 25.3388 | 57.6443 | 0 | 0.5960 | 0.0142 | 26.1323 | 57.3052 | 3.1548 | -0.7935 |
| GradientBoosting | 28.7628 | 25.8557 | 58.0785 | 0 | 3.8475 | 0.0058 | 26.2785 | 58.1013 | 1.1792 | -0.4228 |
| DecisionTree | 29.0543 | 26.0957 | 58.1524 | 0 | 0.0491 | 0.0014 | 26.5676 | 60.3755 | 0.2620 | -0.4719 |
| Persistence | 30.8633 | 26.1642 | 66.4399 | 0 | 0.0000 | 0.0000 | 26.1642 | 66.4399 | 0.0000 | 0.0000 |
| Lasso | 31.3380 | 26.7853 | 61.4341 | 0 | 0.0857 | 0.0019 | 27.3751 | 60.1279 | -2.3737 | -0.5898 |
| Ridge | 31.2414 | 27.4487 | 60.0976 | 0 | 0.0166 | 0.0020 | 27.5542 | 60.2441 | -4.9092 | -0.1055 |

Other Notebook 23 baselines (MAE, RMSE Wh): {"LinearRegression": [27.5565, 60.2512], "Seasonal naive 24h": [53.3153, 115.3961], "Historical mean": [53.9553, 92.4063]}. Best overall validation model: **RandomForest**. Leading tuned family: **RandomForest**. Train/validation gaps and fold variation are descriptive evidence of possible overfitting, not proof. Validation has been inspected across milestones; choosing a model on it is optimistic. Persistence remains a serious final candidate.

## Error analysis
Training target median and 90th percentile: [60.0, 215.0] Wh; training 90th percentile absolute next-step change: 80.00 Wh. Large error is the validation 95th-percentile absolute error (105.95 Wh). Change and consumption groups use realized targets and are retrospective.

| category | group | n | mae | persistence_mae |
| --- | --- | --- | --- | --- |
| hour | 0 | 126 | 6.7333 | 7.9365 |
| hour | 1 | 126 | 7.6172 | 8.0159 |
| hour | 2 | 126 | 6.8690 | 8.0952 |
| hour | 3 | 126 | 8.1728 | 8.3333 |
| hour | 4 | 123 | 7.4511 | 9.6748 |
| hour | 5 | 120 | 24.4573 | 24.4167 |
| hour | 6 | 120 | 23.8718 | 21.2500 |
| hour | 7 | 120 | 44.8637 | 52.9167 |
| hour | 8 | 120 | 43.1166 | 39.5000 |
| hour | 9 | 120 | 42.9890 | 42.3333 |
| hour | 10 | 120 | 34.7624 | 36.6667 |
| hour | 11 | 120 | 31.6302 | 31.5833 |
| hour | 12 | 120 | 34.0252 | 35.8333 |
| hour | 13 | 120 | 19.0352 | 18.6667 |
| hour | 14 | 120 | 19.6314 | 17.8333 |
| hour | 15 | 124 | 21.2682 | 21.4516 |
| hour | 16 | 126 | 40.3184 | 46.5873 |
| hour | 17 | 126 | 77.5111 | 96.7460 |
| hour | 18 | 126 | 48.5906 | 44.5238 |
| hour | 19 | 126 | 21.8082 | 15.7937 |
| hour | 20 | 126 | 17.7365 | 16.4286 |
| hour | 21 | 126 | 12.5214 | 9.3651 |
| hour | 22 | 126 | 7.8351 | 8.2540 |
| hour | 23 | 126 | 7.9202 | 8.0952 |
| day_type | weekday | 2160 | 23.6313 | 24.7500 |
| day_type | weekend | 799 | 29.9549 | 29.9875 |
| consumption | high | 223 | 129.8742 | 153.2735 |
| consumption | low | 1544 | 10.5802 | 9.2422 |
| consumption | medium | 1192 | 24.8991 | 24.3037 |
| change | other | 2734 | 14.5311 | 11.3789 |
| change | rapid | 225 | 156.6646 | 205.8222 |
| large_error | other | 2811 | 15.4312 | 15.7702 |
| large_error | top 5% error | 148 | 213.5156 | 223.5811 |

Largest errors:

| date | target_next_10m | energy_current | prediction | absolute_error |
| --- | --- | --- | --- | --- |
| 2016-04-22 12:30:00 | 750.0000 | 90 | 136.3398 | 613.6602 |
| 2016-05-06 07:20:00 | 670.0000 | 70 | 76.6292 | 593.3708 |
| 2016-04-22 17:40:00 | 870.0000 | 380 | 308.3428 | 561.6572 |
| 2016-04-22 10:20:00 | 680.0000 | 130 | 145.8161 | 534.1839 |
| 2016-04-22 08:40:00 | 610.0000 | 70 | 88.9277 | 521.0723 |
| 2016-04-29 11:30:00 | 780.0000 | 300 | 268.0606 | 511.9394 |
| 2016-04-16 16:10:00 | 730.0000 | 300 | 219.7904 | 510.2096 |
| 2016-04-30 09:50:00 | 840.0000 | 490 | 373.8380 | 466.1620 |
| 2016-04-30 12:10:00 | 570.0000 | 80 | 126.2779 | 443.7221 |
| 2016-04-18 17:30:00 | 530.0000 | 130 | 165.2055 | 364.7945 |

## Paired moving-block bootstrap
For RandomForest, persistence absolute error minus candidate absolute error averages 0.8254 Wh; the 95% percentile interval is [-0.2150, 1.9520] Wh. Seed 42, 2,000 replicates, contiguous 144-observation (one day) blocks sampled with replacement. Blocks preserve within-block pairing and dependence but not dependence across blocks; block length is a heuristic. Selection on this validation set induces optimism, and this exploratory interval is not independent confirmation.

## Limitations and reproducibility
One historical home, naive timestamps and weather interpolation limit generalization; this is rolling one-step forecasting, not recursive forecasting. No neural networks or model artifacts were created. Fixed seeds are 42. Versions: Python 3.12.10, scikit-learn 1.10.0, pandas 3.1.2, NumPy 2.5.5. Execution elapsed to report generation: 280.93 seconds. Full search results, figures and diagnostics are retained in the executed notebook. The exploratory classical candidate for final evaluation is RandomForest, alongside persistence; the reserved test remains untouched.
