# Final held-out energy forecasting evaluation

## Frozen protocol and provenance
The [evaluation protocol](27_energy_evaluation_protocol.md) was written before test prediction; its SHA-256 was verified unchanged before scoring. Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. This research demonstrates forecasting methodology, not clinical migraine prediction accuracy.

Training 13796, validation 2959, test 2960; boundaries 2016-04-16 15:20:00 and 2016-05-07 04:40:00. Twenty-four features and 18 × 5 sequences reproduce Notebooks 21–26. The target is t + 10 minutes and the current t measurement is assumed available. The frozen protocol specifies configurations, preprocessing, seeds and test analysis. ANN was selected as primary neural candidate from exploratory validation; tuned Random Forest was selected as primary classical candidate; persistence is the reference. All models fit original training only. Neural early stopping used validation and restored in-memory checkpoints. Neural predictions are equal-weight three-seed ensembles; seed metrics are separate.

## Validation and held-out comparison
All models use identical 2,959 validation and 2,960 test cutoffs. Metrics are in Wh except MSE (Wh²), R² and percentages. Improvement is relative to persistence; signed error is prediction minus observed. Negative predictions were not clipped. The test results did not change selection.

| model | val_mae | val_mse | val_rmse | val_r2 | val_signed_error | val_improvement_pct | val_negative | val_errors_over_300 | test_mae | test_mse | test_rmse | test_r2 | test_signed_error | test_improvement_pct | test_negative | test_errors_over_300 | val_inference | test_inference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Historical mean | 53.9553 | 8538.9326 | 92.4063 | -0.0033 | 5.3146 | -106.2176 | 0 | 69 | 52.8117 | 8263.4931 | 90.9038 | -0.0004 | 1.7887 | -97.4519 | 0 | 74 | 0.0025 | 0.0007 |
| Persistence | 26.1642 | 4414.2616 | 66.4399 | 0.4813 | 0.0203 | 0.0000 | 0 | 44 | 26.7466 | 4468.6824 | 66.8482 | 0.4590 | -0.1250 | 0.0000 | 0 | 38 | 0.0002 | 0.0002 |
| Seasonal naive 24h | 53.3153 | 13316.2555 | 115.3961 | -0.5647 | 0.7300 | -103.7716 | 0 | 122 | 52.5068 | 11988.4459 | 109.4918 | -0.4513 | -1.5338 | -96.3117 | 0 | 116 | 0.0012 | 0.0013 |
| Ridge | 27.4487 | 3611.7272 | 60.0976 | 0.5756 | 1.3922 | -4.9092 | 0 | 27 | 27.2305 | 3616.5833 | 60.1380 | 0.5622 | 1.0682 | -1.8090 | 0 | 27 | 0.0073 | 0.0073 |
| Lasso | 26.7853 | 3774.1441 | 61.4341 | 0.5565 | 1.1760 | -2.3737 | 0 | 28 | 26.3290 | 3742.5768 | 61.1766 | 0.5469 | -0.0193 | 1.5613 | 0 | 31 | 0.0103 | 0.0079 |
| DecisionTree | 26.0957 | 3381.7000 | 58.1524 | 0.6027 | 2.5355 | 0.2620 | 0 | 21 | 26.3119 | 3631.4917 | 60.2619 | 0.5604 | 1.4901 | 1.6252 | 0 | 28 | 0.0054 | 0.0059 |
| RandomForest | 25.3388 | 3322.8681 | 57.6443 | 0.6096 | 1.9926 | 3.1548 | 0 | 19 | 25.4285 | 3454.8828 | 58.7783 | 0.5817 | 0.8687 | 4.9282 | 0 | 26 | 0.0692 | 0.0713 |
| GradientBoosting | 25.8557 | 3373.1106 | 58.0785 | 0.6037 | 1.7627 | 1.1792 | 0 | 19 | 25.5179 | 3437.9535 | 58.6341 | 0.5838 | -0.0383 | 4.5938 | 0 | 24 | 0.0273 | 0.0316 |
| ANN | 22.9070 | 3528.4420 | 59.4007 | 0.5854 | -7.6990 | 12.4494 | 0 | 30 | 23.3554 | 3623.7964 | 60.1980 | 0.5613 | -8.0131 | 12.6791 | 0 | 31 | 0.0089 | 0.0053 |
| RNN | 23.6675 | 3630.9387 | 60.2573 | 0.5734 | -7.0707 | 9.5427 | 0 | 30 | 24.2580 | 3743.9462 | 61.1878 | 0.5468 | -7.5663 | 9.3046 | 0 | 32 | 0.0386 | 0.0251 |
| LSTM | 23.2223 | 3533.5091 | 59.4433 | 0.5848 | -7.2703 | 11.2443 | 0 | 29 | 23.8192 | 3666.2523 | 60.5496 | 0.5562 | -7.8129 | 10.9449 | 0 | 28 | 0.1031 | 0.0881 |
| GRU | 23.2302 | 3520.6459 | 59.3350 | 0.5863 | -6.4720 | 11.2140 | 0 | 28 | 23.8544 | 3669.5002 | 60.5764 | 0.5558 | -6.9922 | 10.8132 | 0 | 31 | 0.1537 | 0.1464 |
| Transformer | 23.6018 | 3726.2896 | 61.0433 | 0.5622 | -8.0037 | 9.7939 | 0 | 33 | 23.9063 | 3759.9862 | 61.3187 | 0.5448 | -8.5897 | 10.6194 | 0 | 33 | 0.3879 | 0.3882 |

## Individual neural seeds
| model | seed | val_mae | val_mse | val_rmse | val_r2 | val_signed_error | val_improvement_pct | val_negative | val_errors_over_300 | test_mae | test_mse | test_rmse | test_r2 | test_signed_error | test_improvement_pct | test_negative | test_errors_over_300 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANN | 11 | 23.1475 | 3513.2125 | 59.2724 | 0.5872 | -7.3094 | 11.5302 | 0 | 28 | 23.5494 | 3628.0950 | 60.2337 | 0.5608 | -7.6780 | 11.9538 | 0 | 32 |
| ANN | 42 | 23.0858 | 3565.5714 | 59.7124 | 0.5810 | -8.2946 | 11.7659 | 0 | 29 | 23.5950 | 3663.4379 | 60.5263 | 0.5565 | -8.7770 | 11.7831 | 0 | 34 |
| ANN | 123 | 22.9558 | 3542.2800 | 59.5171 | 0.5838 | -7.4930 | 12.2626 | 0 | 30 | 23.3941 | 3615.8717 | 60.1321 | 0.5623 | -7.5842 | 12.5342 | 0 | 30 |
| RNN | 11 | 23.8726 | 3638.0534 | 60.3163 | 0.5725 | -6.6273 | 8.7587 | 0 | 30 | 24.5309 | 3760.3197 | 61.3214 | 0.5448 | -7.1538 | 8.2842 | 0 | 30 |
| RNN | 42 | 23.7154 | 3633.6907 | 60.2801 | 0.5730 | -7.4026 | 9.3596 | 0 | 30 | 24.2942 | 3754.6680 | 61.2753 | 0.5455 | -7.8920 | 9.1690 | 0 | 32 |
| RNN | 123 | 23.6525 | 3637.7055 | 60.3134 | 0.5726 | -7.1823 | 9.5999 | 0 | 30 | 24.1850 | 3735.3298 | 61.1173 | 0.5478 | -7.6530 | 9.5773 | 0 | 31 |
| LSTM | 11 | 23.2489 | 3558.0674 | 59.6495 | 0.5819 | -7.2805 | 11.1423 | 0 | 29 | 23.8028 | 3683.1186 | 60.6887 | 0.5541 | -7.7440 | 11.0063 | 0 | 28 |
| LSTM | 42 | 23.3700 | 3563.3827 | 59.6941 | 0.5813 | -7.4891 | 10.6797 | 0 | 30 | 23.9614 | 3698.1860 | 60.8127 | 0.5523 | -8.1047 | 10.4133 | 0 | 30 |
| LSTM | 123 | 23.1929 | 3496.0243 | 59.1272 | 0.5892 | -7.0414 | 11.3564 | 0 | 28 | 23.8411 | 3636.9413 | 60.3071 | 0.5597 | -7.5899 | 10.8631 | 0 | 29 |
| GRU | 11 | 23.3616 | 3535.3448 | 59.4588 | 0.5846 | -6.2041 | 10.7116 | 0 | 28 | 23.9474 | 3681.3809 | 60.6744 | 0.5543 | -6.6381 | 10.4659 | 0 | 30 |
| GRU | 42 | 23.2819 | 3544.6637 | 59.5371 | 0.5835 | -6.7229 | 11.0162 | 0 | 30 | 23.8749 | 3693.6983 | 60.7758 | 0.5528 | -7.3452 | 10.7367 | 0 | 31 |
| GRU | 123 | 23.1740 | 3497.1784 | 59.1369 | 0.5891 | -6.4890 | 11.4289 | 0 | 28 | 23.8537 | 3648.0296 | 60.3989 | 0.5584 | -6.9933 | 10.8160 | 0 | 32 |
| Transformer | 11 | 23.6947 | 3691.7631 | 60.7599 | 0.5662 | -7.5564 | 9.4386 | 0 | 32 | 24.0496 | 3731.7074 | 61.0877 | 0.5482 | -8.2561 | 10.0835 | 0 | 34 |
| Transformer | 42 | 23.6271 | 3719.0222 | 60.9838 | 0.5630 | -7.9602 | 9.6971 | 0 | 32 | 23.8102 | 3739.5642 | 61.1520 | 0.5473 | -8.5104 | 10.9788 | 0 | 34 |
| Transformer | 123 | 23.9088 | 3810.6536 | 61.7305 | 0.5523 | -8.4943 | 8.6203 | 0 | 34 | 24.2972 | 3849.4591 | 62.0440 | 0.5340 | -9.0027 | 9.1580 | 0 | 37 |

Mean and sample standard deviation of per-seed metrics, distinct from ensemble metrics:

| model | val_mae mean | val_mae std | test_mae mean | test_mae std | test_rmse mean | test_rmse std |
| --- | --- | --- | --- | --- | --- | --- |
| ANN | 23.0630 | 0.0978 | 23.5129 | 0.1053 | 60.2974 | 0.2047 |
| GRU | 23.2725 | 0.0942 | 23.8920 | 0.0491 | 60.6164 | 0.1950 |
| LSTM | 23.2706 | 0.0905 | 23.8684 | 0.0828 | 60.6028 | 0.2635 |
| RNN | 23.7468 | 0.1134 | 24.3367 | 0.1768 | 61.2380 | 0.1070 |
| Transformer | 23.7435 | 0.1471 | 24.0523 | 0.2435 | 61.4279 | 0.5345 |

Training details:

| model | seed | epochs | best_epoch | seconds | parameters |
| --- | --- | --- | --- | --- | --- |
| ANN | 11 | 26 | 21 | 20.0419 | 1345 |
| ANN | 42 | 25 | 20 | 18.5330 | 1345 |
| ANN | 123 | 30 | 28 | 22.5382 | 1345 |
| RNN | 11 | 26 | 21 | 111.8969 | 385 |
| RNN | 42 | 30 | 28 | 79.1834 | 385 |
| RNN | 123 | 30 | 29 | 47.5101 | 385 |
| LSTM | 11 | 30 | 30 | 46.6266 | 1489 |
| LSTM | 42 | 30 | 28 | 42.2247 | 1489 |
| LSTM | 123 | 30 | 29 | 43.0673 | 1489 |
| GRU | 11 | 30 | 29 | 85.0955 | 1121 |
| GRU | 42 | 30 | 27 | 82.6642 | 1121 |
| GRU | 123 | 30 | 28 | 93.2608 | 1121 |
| Transformer | 11 | 27 | 22 | 89.8374 | 2337 |
| Transformer | 42 | 30 | 26 | 94.1554 | 2337 |
| Transformer | 123 | 14 | 9 | 41.0196 | 2337 |

## Measurement availability sensitivity
On training and validation only, shift all appliance observations to the latest t − 10 minute reading while retaining target t + 10 minutes; calendar is available at t. Refit the ANN scaler, target scaler and models only on eligible strict training data. Sequence construction was independently checked to end at t − 10. Training count 13795 versus 13796 primary; validation count 2959 versus 2959 primary, using identical cutoffs.

| model | primary_mae | strict_mae | delta |
| --- | --- | --- | --- |
| Persistence | 26.1642 | 37.6614 | 11.4971 |
| RandomForest | 25.3388 | 36.8503 | 11.5115 |
| ANN | 22.9070 | 29.8573 | 6.9504 |

## Held-out uncertainty
Paired moving-block bootstrap estimates comparator absolute error minus candidate absolute error (positive favors candidate). 2,000 replicates, seed 42, primary 144 ten-minute observations; 72 and 288 provide block-length sensitivity. Blocks preserve local pairing and dependence but break dependence at block joins. A short test period, multiple comparisons, validation-based selection and one household limit interpretation; intervals do not establish other-household or clinical generalization.

| comparison | block | point | lower | upper |
| --- | --- | --- | --- | --- |
| ANN vs Persistence | 144 | 3.3912 | 2.4224 | 4.2585 |
| RandomForest vs Persistence | 144 | 1.3181 | 0.0596 | 2.6575 |
| ANN vs RandomForest | 144 | 2.0731 | 1.3486 | 2.6888 |
| ANN vs Persistence | 72 | 3.3912 | 2.5057 | 4.3529 |
| RandomForest vs Persistence | 72 | 1.3181 | 0.0873 | 2.6060 |
| ANN vs RandomForest | 72 | 2.0731 | 1.3131 | 2.8386 |
| ANN vs Persistence | 288 | 3.3912 | 2.3461 | 4.1177 |
| RandomForest vs Persistence | 288 | 1.3181 | -0.0292 | 2.5092 |
| ANN vs RandomForest | 288 | 2.0731 | 1.3597 | 2.5925 |

## Descriptive held-out subgroups
Training-only target thresholds: median 60.00 Wh and 90th percentile 215.00 Wh; training 90th percentile absolute next-step change 80.00 Wh. Consumption and change groups are retrospective, based on realized target; no model adjustments followed. Counts and large errors over 300 Wh are included.

| category | group | model | n | mae | rmse | signed_error | large_errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| consumption | high | Persistence | 240 | 149.4167 | 198.6580 | -58.6667 | 34 |
| consumption | high | RandomForest | 240 | 126.4477 | 176.5672 | -93.6656 | 26 |
| consumption | high | ANN | 240 | 143.2301 | 193.0300 | -120.0108 | 31 |
| consumption | low | Persistence | 1502 | 8.8482 | 17.4526 | 3.1225 | 0 |
| consumption | low | RandomForest | 1502 | 9.2947 | 17.2791 | 5.3070 | 0 |
| consumption | low | ANN | 1502 | 7.3618 | 12.4064 | 2.9540 | 0 |
| consumption | medium | Persistence | 1218 | 24.6470 | 52.0373 | 7.4056 | 4 |
| consumption | medium | RandomForest | 1218 | 25.4189 | 43.4151 | 14.0229 | 0 |
| consumption | medium | ANN | 1218 | 19.4575 | 35.7045 | 0.5312 | 0 |
| change | other | Persistence | 2725 | 11.4092 | 17.2121 | 1.0826 | 0 |
| change | other | RandomForest | 2725 | 13.8388 | 22.6676 | 5.3223 | 0 |
| change | other | ANN | 2725 | 11.1253 | 18.9615 | -2.0494 | 0 |
| change | rapid decrease | Persistence | 121 | 184.9587 | 205.4907 | 184.9587 | 13 |
| change | rapid decrease | RandomForest | 121 | 109.0408 | 125.3251 | 102.3160 | 0 |
| change | rapid decrease | ANN | 121 | 90.5838 | 108.7400 | 80.3382 | 0 |
| change | rapid increase | Persistence | 114 | 225.4386 | 253.2352 | -225.4386 | 25 |
| change | rapid increase | RandomForest | 114 | 213.7156 | 246.4810 | -213.2636 | 26 |
| change | rapid increase | ANN | 114 | 244.3419 | 270.0868 | -244.3419 | 31 |
| hour | 0 | Persistence | 120 | 6.4167 | 9.2646 | 0.5833 | 0 |
| hour | 0 | RandomForest | 120 | 5.5263 | 6.8621 | 0.3141 | 0 |
| hour | 0 | ANN | 120 | 5.7119 | 7.1610 | 0.2693 | 0 |
| hour | 1 | Persistence | 120 | 7.3333 | 9.5743 | -0.1667 | 0 |
| hour | 1 | RandomForest | 120 | 5.8250 | 6.9649 | -1.3349 | 0 |
| hour | 1 | ANN | 120 | 5.9755 | 7.0602 | -1.3444 | 0 |
| hour | 2 | Persistence | 120 | 9.0833 | 11.4382 | -0.2500 | 0 |
| hour | 2 | RandomForest | 120 | 7.3003 | 8.5468 | -0.8080 | 0 |
| hour | 2 | ANN | 120 | 7.1604 | 8.5349 | -0.7636 | 0 |
| hour | 3 | Persistence | 120 | 7.0000 | 9.6609 | 0.3333 | 0 |
| hour | 3 | RandomForest | 120 | 5.6536 | 6.8758 | 0.0827 | 0 |
| hour | 3 | ANN | 120 | 5.8729 | 6.8876 | 0.1619 | 0 |
| hour | 4 | Persistence | 122 | 6.9672 | 11.1252 | -2.3770 | 0 |
| hour | 4 | RandomForest | 122 | 6.7973 | 10.2029 | -3.0784 | 0 |
| hour | 4 | ANN | 122 | 6.8903 | 9.9558 | -2.5667 | 0 |
| hour | 5 | Persistence | 126 | 16.8254 | 44.3113 | 0.0000 | 0 |
| hour | 5 | RandomForest | 126 | 16.0597 | 39.5816 | 0.9614 | 0 |
| hour | 5 | ANN | 126 | 13.7087 | 39.7193 | -2.6938 | 0 |
| hour | 6 | Persistence | 126 | 17.6190 | 41.4614 | 0.0000 | 0 |
| hour | 6 | RandomForest | 126 | 17.3089 | 30.2584 | 4.3258 | 0 |
| hour | 6 | ANN | 126 | 15.0449 | 33.8792 | -3.4358 | 0 |
| hour | 7 | Persistence | 126 | 38.8095 | 82.1294 | -14.6825 | 2 |
| hour | 7 | RandomForest | 126 | 39.0306 | 77.7939 | -9.2273 | 2 |
| hour | 7 | ANN | 126 | 36.7665 | 82.7281 | -23.1087 | 3 |
| hour | 8 | Persistence | 126 | 51.6667 | 96.5393 | 10.8730 | 2 |
| hour | 8 | RandomForest | 126 | 44.0613 | 73.8476 | 9.7143 | 1 |
| hour | 8 | ANN | 126 | 37.7121 | 75.5440 | -8.7295 | 2 |
| hour | 9 | Persistence | 126 | 49.7619 | 114.7011 | -9.1270 | 8 |
| hour | 9 | RandomForest | 126 | 46.0234 | 102.8349 | -9.6812 | 5 |
| hour | 9 | ANN | 126 | 41.5676 | 101.0462 | -21.1122 | 5 |
| hour | 10 | Persistence | 126 | 37.5397 | 77.4340 | 8.0159 | 3 |
| hour | 10 | RandomForest | 126 | 33.0859 | 65.3422 | 7.0860 | 2 |
| hour | 10 | ANN | 126 | 31.4827 | 65.2104 | -6.0384 | 2 |
| hour | 11 | Persistence | 126 | 46.0317 | 105.3867 | -4.9206 | 5 |
| hour | 11 | RandomForest | 126 | 40.3263 | 93.0944 | -12.3782 | 4 |
| hour | 11 | ANN | 126 | 39.7746 | 98.4458 | -24.5571 | 4 |
| hour | 12 | Persistence | 126 | 30.4762 | 66.3205 | 4.1270 | 1 |
| hour | 12 | RandomForest | 126 | 28.5134 | 57.2607 | 5.5740 | 0 |
| hour | 12 | ANN | 126 | 24.7695 | 56.4723 | -6.7736 | 0 |
| hour | 13 | Persistence | 126 | 30.0000 | 74.9815 | 1.4286 | 2 |
| hour | 13 | RandomForest | 126 | 28.7286 | 61.3775 | -0.1641 | 1 |
| hour | 13 | ANN | 126 | 27.3813 | 65.1207 | -10.0148 | 2 |
| hour | 14 | Persistence | 126 | 23.2540 | 65.1555 | -1.5079 | 2 |
| hour | 14 | RandomForest | 126 | 24.7162 | 63.0822 | -0.5490 | 2 |
| hour | 14 | ANN | 126 | 21.3765 | 61.3874 | -8.7037 | 2 |
| hour | 15 | Persistence | 126 | 17.6190 | 37.8174 | 0.3175 | 0 |
| hour | 15 | RandomForest | 126 | 17.2510 | 37.3834 | 4.8503 | 0 |
| hour | 15 | ANN | 126 | 16.4011 | 35.8352 | -4.4660 | 0 |
| hour | 16 | Persistence | 126 | 36.9841 | 76.7184 | -6.5079 | 2 |
| hour | 16 | RandomForest | 126 | 38.3539 | 77.2424 | -10.8228 | 2 |
| hour | 16 | ANN | 126 | 37.4917 | 78.9512 | -19.5684 | 2 |
| hour | 17 | Persistence | 126 | 82.7778 | 137.2722 | -7.5397 | 7 |
| hour | 17 | RandomForest | 126 | 72.7079 | 121.5117 | -13.5115 | 6 |
| hour | 17 | ANN | 126 | 73.0126 | 126.9682 | -35.8091 | 7 |
| hour | 18 | Persistence | 120 | 40.2500 | 86.2796 | 8.0833 | 3 |
| hour | 18 | RandomForest | 120 | 46.0538 | 74.9182 | 23.0350 | 1 |
| hour | 18 | ANN | 120 | 36.8746 | 75.2461 | -4.7408 | 1 |
| hour | 19 | Persistence | 120 | 15.1667 | 25.9808 | 2.1667 | 0 |
| hour | 19 | RandomForest | 120 | 19.7940 | 34.7658 | 11.3500 | 0 |
| hour | 19 | ANN | 120 | 14.2307 | 21.7842 | 0.1676 | 0 |
| hour | 20 | Persistence | 120 | 28.1667 | 62.7827 | 3.5000 | 1 |
| hour | 20 | RandomForest | 120 | 27.5744 | 47.2555 | 8.4968 | 0 |
| hour | 20 | ANN | 120 | 24.5237 | 54.3256 | -3.8432 | 1 |
| hour | 21 | Persistence | 120 | 14.4167 | 34.6530 | 4.4167 | 0 |
| hour | 21 | RandomForest | 120 | 16.5308 | 34.0274 | 7.9101 | 0 |
| hour | 21 | ANN | 120 | 12.4080 | 29.8506 | 1.5367 | 0 |
| hour | 22 | Persistence | 120 | 8.9167 | 11.9373 | 0.9167 | 0 |
| hour | 22 | RandomForest | 120 | 8.5419 | 10.7055 | 1.1755 | 0 |
| hour | 22 | ANN | 120 | 7.9739 | 10.1630 | 0.2631 | 0 |
| hour | 23 | Persistence | 120 | 12.5833 | 36.6401 | 0.2500 | 0 |
| hour | 23 | RandomForest | 120 | 9.0498 | 19.6453 | -0.6501 | 0 |
| hour | 23 | ANN | 120 | 11.0486 | 31.6567 | -2.9911 | 0 |
| day_type | weekday | Persistence | 2124 | 24.5480 | 62.2703 | -0.1507 | 21 |
| day_type | weekday | RandomForest | 2124 | 23.9817 | 56.3655 | 1.6244 | 16 |
| day_type | weekday | ANN | 2124 | 21.6359 | 56.4206 | -6.9277 | 19 |
| day_type | weekend | Persistence | 836 | 32.3325 | 77.2687 | -0.0598 | 17 |
| day_type | weekend | RandomForest | 836 | 29.1042 | 64.5037 | -1.0512 | 10 |
| day_type | weekend | ANN | 836 | 27.7241 | 68.8693 | -10.7706 | 12 |

## Interpretation and limitations
Earlier explainability analyses found strong dependence on current energy and recent history; block permutation and occlusion disrupt dependencies and are not causal. The held-out period is later than the selection period, but a single home and short period cannot establish transportability. Validation was reused for early stopping and multiple comparisons. Wh measurements at cutoff are assumed available; the stricter scenario tests sensitivity on validation only. Neural architectures use different input representations from ANN and classical models. Do not interpret best test performance as a new independently validated selection. Future migraine research would require distinct data, clinically appropriate methods and independent validation.

## Reproducibility and computational cost
Python 3.12.10, PyTorch 2.9.1+cpu, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0; seeds 11, 42, 123; CPU two threads. Elapsed through report generation 1019.03 seconds. Neural training times and parameter counts are above; classical fit seconds: {"Ridge": 0.07129259966313839, "Lasso": 0.3612854997627437, "DecisionTree": 0.22085250029340386, "RandomForest": 2.325312600005418, "GradientBoosting": 17.0060768998228}. Validation reproduction checks used 0.02 Wh tolerance; all passed before test scoring. Warnings: []. No raw datasets or model checkpoints were saved. Run from repository root with the dedicated ml/.venv and existing UCI archive configured as in Notebook 25.

## Frozen comparison findings

The primary ANN ensemble achieved held-out MAE 23.3554 Wh versus 26.7466 Wh for persistence (12.68% improvement) and 25.4285 Wh for the preselected forest. The paired 144-observation block intervals for improvement were [2.4224, 4.2585] Wh versus persistence and [1.3486, 2.6888] Wh versus forest. This later period supports the observed validation MAE advantage within this household and measurement assumption, without establishing other-household generalization.

The forest had lower held-out RMSE (58.7783 Wh versus ANN 60.1980 Wh) and fewer errors above 300 Wh (26 versus 31). On 114 rapid increases the forest MAE was 213.7156 Wh versus ANN 244.3419 Wh; on 121 rapid decreases ANN MAE was 90.5838 Wh versus forest 109.0408 Wh. These groups use observed outcomes and are descriptive. ANN average signed error was ?8.0131 Wh, compared with forest +0.8687 Wh. The ANN retained the lowest ensemble MAE among the frozen neural families; this held-out observation does not authorize a new model-selection claim.

On common validation cutoffs, removing the current reading increased persistence MAE by 11.4971 Wh, forest by 11.5115 Wh, and ANN by 6.9504 Wh. The availability assumption therefore materially affects the comparison; the strict scenario was not evaluated on test. Additional recurrent or Transformer complexity did not improve upon the preselected ANN ensemble in this frozen comparison. Training times were host-dependent and most recurrent models reached the epoch limit. Bootstrap intervals are conditional on one household and a short period; they are not evidence of clinical or cross-household generalization.
