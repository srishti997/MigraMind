# Attention, Transformers and explainability for energy forecasting

## Objective and provenance
Forecast next-10-minute appliance energy in Wh, assuming the current interval reading is available at cutoff. Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. Energy forecasting performance does not establish migraine prediction accuracy.

## Data and leakage controls
Notebook 25 construction is reproduced: 24 engineered features; 13796 training, 2959 validation, 2960 reserved test examples; boundaries 2016-04-16 15:20:00 and 2016-05-07 04:40:00. Sequence inputs have shape (13796, 18, 5) and (2959, 18, 5): 18 chronological readings with energy and four cyclical calendar values. The first and last positions are 170 minutes apart. Each sequence ends at its cutoff; target follows by ten minutes. Unique training-history readings fit the sequence scaler once each, ANN and target scalers fit training examples only. Timestamp, alignment, dimensions, scaler and partition assertions passed. Every validation prediction uses the same 2,959 cutoffs as Notebook 25. Test was not scored or used for selection.

## Attention and architecture
Queries Q, keys K and values V represent learned views of each input. Scaled dot-product attention computes softmax(QKᵀ/√dₖ)V; each row of softmax weights sums to one. Self-attention derives Q, K and V from the same historical sequence; multi-head attention learns multiple projections in parallel. Sinusoidal positional encoding adds position information that the permutation-insensitive operation otherwise lacks. The notebook verifies a labeled 1 × 2 × 2 tensor example. Bidirectional attention within the input window is safe for this one-step objective because every position is at or before the cutoff; no post-cutoff observation or target enters the input.

Transformer: 5 → 16 input projection; fixed sinusoidal positions; one encoder block with two attention heads, residual layer normalization, 16 → 32 ReLU → 16 feed-forward layer, and last-position scalar head. Trainable parameters: 2337. Adam learning rate 0.001, batch 256, standardized-target L1 loss, at most 30 epochs, patience five, best in-memory validation checkpoint, seeds 11, 42 and 123, two CPU threads. Gradient norm clipping at 1 follows Notebook 25 recurrent training; no architecture search was performed. Validation is used for early stopping and comparison and is not independent evaluation.

## Results per seed
| seed | epochs | best_epoch | parameters | train_mae | mae | mse | rmse | r2 | signed_error | negative | train_seconds | inference_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | 27 | 22 | 2337 | 28.4449 | 23.6947 | 3691.7631 | 60.7599 | 0.5662 | -7.5564 | 0 | 17.8895 | 0.0331 |
| 42 | 30 | 26 | 2337 | 28.4329 | 23.6271 | 3719.0222 | 60.9838 | 0.5630 | -7.9602 | 0 | 18.3835 | 0.0328 |
| 123 | 14 | 9 | 2337 | 28.8172 | 23.9088 | 3810.6536 | 61.7305 | 0.5523 | -8.4943 | 0 | 9.0164 | 0.0356 |

Summary (sample standard deviation):

| index | epochs | best_epoch | parameters | train_mae | mae | mse | rmse | r2 | signed_error | negative | train_seconds | inference_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mean | 23.6667 | 19.0000 | 2337.0000 | 28.5650 | 23.7435 | 3740.4796 | 61.1581 | 0.5605 | -8.0037 | 0.0000 | 15.0964 | 0.0338 |
| std | 8.5049 | 8.8882 | 0.0000 | 0.2185 | 0.1471 | 62.2820 | 0.5082 | 0.0073 | 0.4705 | 0.0000 | 5.2713 | 0.0015 |

Mean per-seed Transformer validation MAE is 23.7435 ± 0.1471 Wh; averaging predictions first yields MAE 23.6018 Wh, a different statistic. Notebook 24/25 reference MAEs: persistence 26.1642, tuned forest 25.3388, ANN 23.0630, RNN 23.7468, LSTM 23.2706, GRU 23.2725 Wh. Forest and all ANN seeds were independently reproduced and checked against prior scores. ANN ensemble prediction MAE: 22.9070 Wh. Seed variability is optimization variability, not independent-household uncertainty.

## Explainability
Forest impurity importance is the built-in normalized split-impurity decrease. Individual and grouped permutation results below report MAE changes after shuffling full, contiguous one-day validation blocks with a fixed seed; the final short block remains in place. The same mapping is used for both models. This preserves within-block patterns but changes alignment with targets and other features, breaks inter-block continuity and can generate implausible combinations; correlated features can substitute for one another. Results are predictive sensitivity, not causal effects. ANN importance averages three reproduced seed predictions before scoring.

| feature | rf_impurity | rf_mae_increase | ann_mae_increase |
| --- | --- | --- | --- |
| energy_current | 0.6734 | 19.3629 | 14.2059 |
| energy_lag_10m | 0.0294 | 2.9049 | 3.7969 |
| energy_roll_30m_max | 0.1661 | 1.8256 | 1.3767 |
| energy_roll_30m_mean | 0.0413 | 0.9533 | 1.8308 |
| energy_lag_20m | 0.0083 | 0.5493 | 3.1866 |
| energy_roll_180m_max | 0.0056 | 0.2476 | 0.3194 |
| energy_roll_180m_mean | 0.0083 | 0.2022 | 0.3152 |
| energy_roll_30m_min | 0.0085 | 0.1993 | 3.0809 |
| energy_roll_60m_std | 0.0119 | 0.1487 | 0.4107 |
| energy_roll_30m_std | 0.0073 | 0.1392 | 0.4793 |
| energy_roll_60m_mean | 0.0039 | 0.1108 | 0.3753 |
| energy_roll_180m_std | 0.0052 | 0.1046 | 0.4603 |
| energy_roll_60m_max | 0.0054 | 0.0622 | 0.1489 |
| energy_lag_60m | 0.0014 | 0.0434 | 0.1089 |
| weekday_cos | 0.0013 | 0.0372 | 0.0454 |
| weekday_sin | 0.0011 | 0.0152 | 0.2238 |
| weekday | 0.0007 | 0.0123 | 0.0431 |
| energy_lag_30m | 0.0016 | 0.0115 | 0.3156 |
| energy_roll_60m_min | 0.0018 | 0.0080 | 0.2784 |
| energy_roll_180m_min | 0.0005 | 0.0071 | 0.1123 |
| weekend | 0.0000 | 0.0001 | 0.1754 |
| hour | 0.0039 | 0.0000 | 0.0000 |
| hour_cos | 0.0053 | 0.0000 | 0.0000 |
| hour_sin | 0.0076 | 0.0000 | 0.0000 |

Grouped permutation:

| group | rf_mae_increase | ann_mae_increase |
| --- | --- | --- |
| lags | 3.9452 | 8.6527 |
| rolling | 5.0095 | 15.2294 |
| current | 19.3629 | 14.2059 |
| calendar | 0.0676 | 0.1584 |

Temporal occlusion replaces energy in a six-position segment with the median of unique training-history energy, leaving calendar features intact. Changes can make sequences unrealistic and show model sensitivity, not causal effects.

| window | mae_increase |
| --- | --- |
| 1-6 | -0.0106 |
| 7-12 | 0.0510 |
| 13-18 | 17.5295 |

The attention plot averages heads for the first 256 validation examples of seed 11. Attention weights are normalized interactions, not causal effects or a complete account of predictions.

## Bias and large errors
Training target median and 90th percentile: [60.0, 215.0] Wh; rapid change threshold: 80.00 Wh, derived from training. Rapid increases/decreases and consumption groups use realized targets and are retrospective. Signed error is prediction minus actual. L1 loss targets a conditional median; asymmetric conditional distributions can yield negative mean signed error without implementation bias.

| category | group | model | n | mae | rmse | signed_error |
| --- | --- | --- | --- | --- | --- | --- |
| consumption | high | Persistence | 223 | 153.2735 | 205.7841 | -58.9238 |
| consumption | high | Random Forest | 223 | 129.8742 | 181.7034 | -95.6488 |
| consumption | high | ANN ensemble | 223 | 148.1247 | 199.6016 | -123.3860 |
| consumption | high | Transformer ensemble | 223 | 148.8183 | 203.0229 | -131.2583 |
| consumption | low | Persistence | 1544 | 9.2422 | 14.8503 | 2.9080 |
| consumption | low | Random Forest | 1544 | 10.5802 | 16.7991 | 6.8035 |
| consumption | low | ANN ensemble | 1544 | 7.9514 | 11.1558 | 3.1660 |
| consumption | low | Transformer ensemble | 1544 | 8.2473 | 11.7908 | 3.3399 |
| consumption | medium | Persistence | 1192 | 24.3037 | 52.4396 | 7.3070 |
| consumption | medium | Random Forest | 1192 | 24.8991 | 41.3087 | 14.0278 |
| consumption | medium | ANN ensemble | 1192 | 18.8531 | 33.8276 | -0.1296 |
| consumption | medium | Transformer ensemble | 1192 | 20.0648 | 36.8626 | 0.3616 |
| change | other | Persistence | 2734 | 11.3789 | 16.9609 | 0.5304 |
| change | other | Random Forest | 2734 | 14.5311 | 22.8248 | 6.0458 |
| change | other | ANN ensemble | 2734 | 11.6755 | 19.6076 | -2.1716 |
| change | other | Transformer ensemble | 2734 | 11.8897 | 21.3375 | -2.5556 |
| change | rapid decrease | Persistence | 122 | 184.0984 | 205.6935 | 184.0984 |
| change | rapid decrease | Random Forest | 122 | 104.1237 | 120.2660 | 97.4409 |
| change | rapid decrease | ANN ensemble | 122 | 81.6131 | 100.0553 | 74.2608 |
| change | rapid decrease | Transformer ensemble | 122 | 90.1809 | 107.0161 | 78.9616 |
| change | rapid increase | Persistence | 103 | 231.5534 | 262.7986 | -231.5534 |
| change | rapid increase | Random Forest | 103 | 218.8976 | 253.9672 | -218.6497 |
| change | rapid increase | ANN ensemble | 103 | 251.4948 | 281.6077 | -251.4948 |
| change | rapid increase | Transformer ensemble | 103 | 255.6222 | 285.3057 | -255.6222 |
| hour | 0 | Persistence | 126 | 7.9365 | 10.6904 | -0.4762 |
| hour | 0 | Random Forest | 126 | 6.7333 | 8.5111 | -0.0067 |
| hour | 0 | ANN ensemble | 126 | 6.7553 | 8.6123 | -1.1363 |
| hour | 0 | Transformer ensemble | 126 | 7.1995 | 8.9054 | -1.3791 |
| hour | 1 | Persistence | 126 | 8.0159 | 11.0195 | 0.3968 |
| hour | 1 | Random Forest | 126 | 7.6172 | 9.9657 | 0.1663 |
| hour | 1 | ANN ensemble | 126 | 7.1532 | 9.4863 | -0.9482 |
| hour | 1 | Transformer ensemble | 126 | 7.5374 | 9.8978 | -0.8520 |
| hour | 2 | Persistence | 126 | 8.0952 | 10.8379 | -0.1587 |
| hour | 2 | Random Forest | 126 | 6.8690 | 8.8281 | 0.2231 |
| hour | 2 | ANN ensemble | 126 | 6.9114 | 8.4696 | -0.6916 |
| hour | 2 | Transformer ensemble | 126 | 7.2396 | 8.9806 | -0.8469 |
| hour | 3 | Persistence | 126 | 8.3333 | 11.7851 | 0.5556 |
| hour | 3 | Random Forest | 126 | 8.1728 | 10.3837 | 1.3676 |
| hour | 3 | ANN ensemble | 126 | 7.9264 | 10.1792 | 0.4875 |
| hour | 3 | Transformer ensemble | 126 | 8.0826 | 10.3437 | 0.5060 |
| hour | 4 | Persistence | 123 | 9.6748 | 12.3301 | -2.1951 |
| hour | 4 | Random Forest | 123 | 7.4511 | 9.6848 | -2.1597 |
| hour | 4 | ANN ensemble | 123 | 7.5797 | 9.6143 | -2.9871 |
| hour | 4 | Transformer ensemble | 123 | 8.1641 | 10.2273 | -2.8125 |
| hour | 5 | Persistence | 120 | 24.4167 | 58.7438 | -0.9167 |
| hour | 5 | Random Forest | 120 | 24.4573 | 54.5106 | 0.3836 |
| hour | 5 | ANN ensemble | 120 | 20.1592 | 51.3943 | -6.6110 |
| hour | 5 | Transformer ensemble | 120 | 19.7498 | 49.4034 | -6.8289 |
| hour | 6 | Persistence | 120 | 21.2500 | 45.2309 | -3.2500 |
| hour | 6 | Random Forest | 120 | 23.8718 | 43.4042 | 5.8382 |
| hour | 6 | ANN ensemble | 120 | 18.3879 | 45.3421 | -7.1016 |
| hour | 6 | Transformer ensemble | 120 | 18.4927 | 44.4992 | -7.9095 |
| hour | 7 | Persistence | 120 | 52.9167 | 110.5479 | 1.9167 |
| hour | 7 | Random Forest | 120 | 44.8637 | 92.5588 | -5.1600 |
| hour | 7 | ANN ensemble | 120 | 43.5397 | 94.2865 | -18.3585 |
| hour | 7 | Transformer ensemble | 120 | 45.6440 | 97.8133 | -18.6624 |
| hour | 8 | Persistence | 120 | 39.5000 | 88.5249 | -8.1667 |
| hour | 8 | Random Forest | 120 | 43.1166 | 86.2657 | -3.5571 |
| hour | 8 | ANN ensemble | 120 | 36.5855 | 85.2468 | -20.2245 |
| hour | 8 | Transformer ensemble | 120 | 38.3398 | 88.4881 | -20.2186 |
| hour | 9 | Persistence | 120 | 42.3333 | 85.4010 | -0.3333 |
| hour | 9 | Random Forest | 120 | 42.9890 | 81.3631 | 1.5698 |
| hour | 9 | ANN ensemble | 120 | 35.4707 | 77.9748 | -16.4403 |
| hour | 9 | Transformer ensemble | 120 | 37.9361 | 80.3580 | -13.1903 |
| hour | 10 | Persistence | 120 | 36.6667 | 87.6451 | 3.6667 |
| hour | 10 | Random Forest | 120 | 34.7624 | 78.4440 | -3.0234 |
| hour | 10 | ANN ensemble | 120 | 33.6944 | 81.8373 | -13.2538 |
| hour | 10 | Transformer ensemble | 120 | 34.6212 | 85.1348 | -16.2991 |
| hour | 11 | Persistence | 120 | 31.5833 | 78.1612 | -2.4167 |
| hour | 11 | Random Forest | 120 | 31.6302 | 68.8726 | -1.0046 |
| hour | 11 | ANN ensemble | 120 | 28.7569 | 70.6803 | -14.0913 |
| hour | 11 | Transformer ensemble | 120 | 29.8488 | 73.1372 | -12.4719 |
| hour | 12 | Persistence | 120 | 35.8333 | 94.4193 | 5.0000 |
| hour | 12 | Random Forest | 120 | 34.0252 | 81.2398 | 5.2545 |
| hour | 12 | ANN ensemble | 120 | 28.0603 | 81.7682 | -6.5954 |
| hour | 12 | Transformer ensemble | 120 | 32.9063 | 88.5239 | -6.8629 |
| hour | 13 | Persistence | 120 | 18.6667 | 38.4274 | 1.8333 |
| hour | 13 | Random Forest | 120 | 19.0352 | 32.3410 | 8.8673 |
| hour | 13 | ANN ensemble | 120 | 16.5145 | 32.6558 | -1.7118 |
| hour | 13 | Transformer ensemble | 120 | 17.1658 | 34.4553 | -0.5692 |
| hour | 14 | Persistence | 120 | 17.8333 | 41.4327 | 0.5000 |
| hour | 14 | Random Forest | 120 | 19.6314 | 36.1753 | 5.9876 |
| hour | 14 | ANN ensemble | 120 | 14.7471 | 34.7327 | -2.6087 |
| hour | 14 | Transformer ensemble | 120 | 15.9391 | 37.6380 | -3.2712 |
| hour | 15 | Persistence | 124 | 21.4516 | 46.7146 | -5.6452 |
| hour | 15 | Random Forest | 124 | 21.2682 | 44.2470 | -0.1356 |
| hour | 15 | ANN ensemble | 124 | 20.3881 | 45.0676 | -8.2165 |
| hour | 15 | Transformer ensemble | 124 | 21.4819 | 48.0102 | -9.6422 |
| hour | 16 | Persistence | 126 | 46.5873 | 97.6997 | -2.6190 |
| hour | 16 | Random Forest | 126 | 40.3184 | 84.5048 | -5.0500 |
| hour | 16 | ANN ensemble | 126 | 40.0627 | 87.1568 | -17.4761 |
| hour | 16 | Transformer ensemble | 126 | 41.5970 | 91.9032 | -20.3523 |
| hour | 17 | Persistence | 126 | 96.7460 | 157.4020 | -18.0159 |
| hour | 17 | Random Forest | 126 | 77.5111 | 123.9122 | -25.2596 |
| hour | 17 | ANN ensemble | 126 | 88.5094 | 143.0021 | -52.4586 |
| hour | 17 | Transformer ensemble | 126 | 84.3236 | 141.3145 | -53.7421 |
| hour | 18 | Persistence | 126 | 44.5238 | 91.1000 | 19.2857 |
| hour | 18 | Random Forest | 126 | 48.5906 | 73.7691 | 27.5145 |
| hour | 18 | ANN ensemble | 126 | 35.9624 | 72.3530 | -1.0415 |
| hour | 18 | Transformer ensemble | 126 | 38.1335 | 75.2764 | -0.4026 |
| hour | 19 | Persistence | 126 | 15.7937 | 22.3429 | 2.3016 |
| hour | 19 | Random Forest | 126 | 21.8082 | 32.9937 | 15.1107 |
| hour | 19 | ANN ensemble | 126 | 15.4815 | 20.6682 | 1.1184 |
| hour | 19 | Transformer ensemble | 126 | 14.7858 | 20.2494 | 0.3921 |
| hour | 20 | Persistence | 126 | 16.4286 | 36.8502 | 3.4127 |
| hour | 20 | Random Forest | 126 | 17.7365 | 32.7790 | 9.0672 |
| hour | 20 | ANN ensemble | 126 | 14.5278 | 32.5454 | -0.7378 |
| hour | 20 | Transformer ensemble | 126 | 14.7364 | 32.5268 | -1.1514 |
| hour | 21 | Persistence | 126 | 9.3651 | 14.0859 | 3.4921 |
| hour | 21 | Random Forest | 126 | 12.5214 | 16.4035 | 8.2462 |
| hour | 21 | ANN ensemble | 126 | 9.2162 | 12.5976 | 3.5915 |
| hour | 21 | Transformer ensemble | 126 | 9.2853 | 12.6013 | 2.7373 |
| hour | 22 | Persistence | 126 | 8.2540 | 11.4781 | 1.1111 |
| hour | 22 | Random Forest | 126 | 7.8351 | 10.2663 | 1.5752 |
| hour | 22 | ANN ensemble | 126 | 7.5683 | 9.7264 | 1.0776 |
| hour | 22 | Transformer ensemble | 126 | 7.7399 | 9.9093 | 0.3222 |
| hour | 23 | Persistence | 126 | 8.0952 | 10.9834 | 0.9524 |
| hour | 23 | Random Forest | 126 | 7.9202 | 10.1316 | 1.6472 |
| hour | 23 | ANN ensemble | 126 | 7.6342 | 9.6492 | 0.3153 |
| hour | 23 | Transformer ensemble | 126 | 7.6919 | 9.8008 | 0.2676 |

Large errors:

| model | mae | rmse | errors_over_100 | errors_over_300 | max_error |
| --- | --- | --- | --- | --- | --- |
| Persistence | 26.1642 | 66.4399 | 184 | 44 | 660.0000 |
| Random Forest | 25.3388 | 57.6443 | 165 | 19 | 613.6602 |
| ANN ensemble | 22.9070 | 59.4007 | 150 | 30 | 662.7608 |
| Transformer ensemble | 23.6018 | 61.0433 | 159 | 33 | 657.3315 |

## Costs, limitations and reproducibility
Total Transformer training time 45.29 seconds; full notebook elapsed through report generation 63.32 seconds. Inference times and epochs are in the results table; forest fit took 0.57 seconds. The repeated use of one validation period for early stopping, explanations and model comparisons makes findings exploratory. A single home, naive timestamps, current-interval availability assumption and retrospective subgroup definitions limit generalization. Energy sequence modeling may inform future migraine research but does not demonstrate clinical applicability. Warnings captured: []. No serialized models were saved. Versions: Python 3.12.10, PyTorch 2.9.1+cpu, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0; fixed seeds 11, 42, 123.

## Findings

The Transformer mean MAE (23.7435 Wh) improves on persistence and the tuned forest but is higher than the ANN, LSTM and GRU means, and essentially equal to the RNN mean; this does not demonstrate an advantage from attention. It has 2,337 parameters and averaged 15.10 seconds of training per seed, compared with the prior ANN?s 1,345 parameters and 4.33 seconds, so its added complexity is not justified by validation MAE here. Current energy dominates individual forest and ANN permutation sensitivity; the newest six sequence positions dominate energy occlusion. Day-block permutation preserves hour of day exactly, so zero hour-feature changes do not establish those features are unimportant.

ANN ensemble MAE is lower than the forest?s, but its RMSE is higher and it has 30 errors over 300 Wh versus 19 for the forest. For the 103 rapid increases, the ANN, Transformer and forest MAEs are 251.49, 255.62 and 218.90 Wh respectively; for the 122 rapid decreases they are 81.61, 90.18 and 104.12 Wh. These retrospective results suggest different responses to spikes, not causal explanations. Validation selection, correlated inputs, out-of-distribution perturbations, and the single home limit generalization; attention weights do not explain all model decisions.
