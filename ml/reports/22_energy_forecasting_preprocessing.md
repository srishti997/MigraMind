# Leakage-safe energy forecasting preprocessing

## Objective and attribution
Prepare in-memory feature and target matrices for next-10-minute energy forecasting. Source: Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. This is independent educational research, not migraine prediction.

## Methodology and results
Notebook 21 feature construction, target alignment and boundaries were reproduced exactly: 24 predictors; X training (13796, 24), validation (2959, 24), test (2960, 24). Target arrays have matching row counts and remain in Wh. Cutoff and target timestamps are retained. Numeric, missing, infinite and alignment checks passed. Training constant features: [].

StandardScaler computes (x-mean)/population SD; MinMaxScaler computes (x-min)/(max-min); RobustScaler computes (x-median)/(Q75-Q25). All were fitted on training only and transformed each partition without clipping. Independently calculated training mean, variance, extrema, median and IQR matched the fitted parameters. For energy_current, training mean 98.7257, population SD 106.7880, minimum 10.0000, maximum 1080.0000, median 60.0000, Q25 50.0000, Q75 100.0000 Wh. A fictional example demonstrates why fitting on combined partitions leaks information.

## Model-specific strategy
Keep unscaled matrices for decision trees, random forests and gradient boosting. Ordinary linear regression may use unscaled data or scaling for numerical conditioning. StandardScaler is an initial candidate for Ridge, Lasso, artificial neural networks and future RNN/LSTM/GRU experiments, subject to later training-only validation. Sequence construction, training and evaluation are not performed here.

## Limitations
The reading labeled t is assumed available at cutoff t; this is unverified. A stricter later sensitivity test should use only readings through t-10 minutes and shift trailing windows. Validation/test distributions were not used to choose features or scaling. Future migraine work additionally needs reliable observation/report availability, missing-data handling, consent, participant separation and independent validation. No clinical claim or model artifact is produced.
