# Actual energy forecasting with ANN, RNN, LSTM and GRU

## Objective and dataset
Predict appliance energy for the next 10-minute interval in Wh from observations available at the current cutoff. The current interval measurement is assumed available at cutoff. Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. This energy experiment does not establish migraine prediction accuracy.

Notebook 21–24 features and chronological boundaries were reproduced: 24 predictors, 13796 training, 2959 validation, 2960 reserved test examples; boundaries 2016-04-16 15:20:00 and 2016-05-07 04:40:00. The test partition was not scored or used for training or selection. ANN uses all 24 predictors. Recurrent models use appliance readings plus sine/cosine hour and weekday, five features at each of 18 ordered cutoffs. Eighteen 10-minute observation intervals cover three hours of measurements, while first-to-last timestamps are 17 intervals, or 170 minutes apart. The last observation is at the forecast cutoff; the target is 10 minutes later. Historical context before a validation cutoff is allowed.

Sequence arrays: training (13796, 18, 5), validation (2959, 18, 5); ANN arrays (13796, 24) and (2959, 24); target training (13796, 1). Sequence scaler uses 13813 unique eligible training-history observations once each, rather than repeated overlapping windows. ANN and target scalers fit only on original training examples; predictions are inverse-transformed to Wh. Assertions check order, dimensions, target alignment, chronological boundaries, scaler statistics and identical validation timestamps. Validation persistence was recalculated as 26.1642 Wh, matching Notebook 24 on the same complete partition.

## Mathematical foundations and architectures
A tensor is a multidimensional numerical array; inputs have batch × feature or batch × time × feature shapes. Each forward pass maps inputs to a scalar. L1 loss is mean absolute error in standardized target units. Backpropagation computes derivatives through the network and time; Adam uses adaptive first- and second-moment gradient estimates to update weights. Batches are subsets per update and an epoch visits the training dataset once. Recurrent hidden states summarize earlier inputs. Long chains can shrink or amplify gradients; clipping limits the latter. LSTM uses input, forget and output gates and a cell state; GRU uses reset and update gates. Gating provides controlled memory, not guaranteed superior performance. Early stopping restores the in-memory weights with lowest validation loss.

ANN: 24 → 32 ReLU → 16 ReLU → 1. RNN, LSTM and GRU: one recurrent layer with five input features and 16 hidden units, last hidden output → 1. Recurrent models share the same input representation and hidden size; ANN receives different engineered inputs, so performance differences cannot be attributed solely to architecture. All models use CPU, Adam learning rate 0.001, batch size 256, L1 loss, up to 30 epochs, patience five and fixed seeds 11, 42 and 123. Recurrent gradients are clipped to norm 1. Two CPU threads are used. Validation determines early stopping and is therefore a model-selection partition, not independent evaluation.

## Per-run results
| model | seed | epochs | best_epoch | parameters | train_mae | val_mae | val_mse | val_rmse | val_r2 | signed_error | negative | improvement_pct | train_seconds | inference_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANN | 11 | 26 | 21 | 1345 | 27.1385 | 23.1475 | 3513.2125 | 59.2724 | 0.5872 | -7.3094 | 0 | 11.5302 | 4.2930 | 0.0002 |
| ANN | 42 | 25 | 20 | 1345 | 27.1648 | 23.0858 | 3565.5714 | 59.7124 | 0.5810 | -8.2946 | 0 | 11.7659 | 3.9565 | 0.0002 |
| ANN | 123 | 30 | 28 | 1345 | 27.2123 | 22.9558 | 3542.2800 | 59.5171 | 0.5838 | -7.4930 | 0 | 12.2626 | 4.7488 | 0.0002 |
| RNN | 11 | 26 | 21 | 385 | 28.6893 | 23.8726 | 3638.0534 | 60.3163 | 0.5725 | -6.6273 | 0 | 8.7587 | 7.4813 | 0.0032 |
| RNN | 42 | 30 | 28 | 385 | 28.4171 | 23.7154 | 3633.6907 | 60.2801 | 0.5730 | -7.4026 | 0 | 9.3596 | 8.5776 | 0.0035 |
| RNN | 123 | 30 | 29 | 385 | 28.3867 | 23.6525 | 3637.7055 | 60.3134 | 0.5726 | -7.1823 | 0 | 9.5999 | 8.6288 | 0.0022 |
| LSTM | 11 | 30 | 30 | 1489 | 28.0378 | 23.2489 | 3558.0674 | 59.6495 | 0.5819 | -7.2805 | 0 | 11.1423 | 9.4672 | 0.0052 |
| LSTM | 42 | 30 | 28 | 1489 | 28.0999 | 23.3700 | 3563.3827 | 59.6941 | 0.5813 | -7.4891 | 0 | 10.6797 | 8.1954 | 0.0047 |
| LSTM | 123 | 30 | 29 | 1489 | 27.8324 | 23.1929 | 3496.0243 | 59.1272 | 0.5892 | -7.0414 | 0 | 11.3564 | 8.6163 | 0.0032 |
| GRU | 11 | 30 | 29 | 1121 | 28.1098 | 23.3616 | 3535.3448 | 59.4588 | 0.5846 | -6.2041 | 0 | 10.7116 | 17.0641 | 0.0084 |
| GRU | 42 | 30 | 27 | 1121 | 28.0998 | 23.2819 | 3544.6637 | 59.5371 | 0.5835 | -6.7229 | 0 | 11.0162 | 17.1157 | 0.0157 |
| GRU | 123 | 30 | 28 | 1121 | 27.9398 | 23.1740 | 3497.1784 | 59.1369 | 0.5891 | -6.4890 | 0 | 11.4289 | 16.8682 | 0.0155 |

## Seed summaries
| model | train_mae mean | train_mae std | val_mae mean | val_mae std | val_rmse mean | val_rmse std | val_mse mean | val_mse std | val_r2 mean | val_r2 std | signed_error mean | signed_error std | negative mean | negative max | train_seconds mean | train_seconds std | inference_seconds mean | inference_seconds std | parameters first | epochs mean | epochs min | epochs max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANN | 27.1719 | 0.0374 | 23.0630 | 0.0978 | 59.5006 | 0.2205 | 3540.3546 | 26.2325 | 0.5840 | 0.0031 | -7.6990 | 0.5239 | 0.0000 | 0 | 4.3328 | 0.3976 | 0.0002 | 0.0000 | 1345 | 27.0000 | 25 | 30 |
| GRU | 28.0498 | 0.0954 | 23.2725 | 0.0942 | 59.3776 | 0.2121 | 3525.7290 | 25.1607 | 0.5857 | 0.0030 | -6.4720 | 0.2598 | 0.0000 | 0 | 17.0160 | 0.1306 | 0.0132 | 0.0042 | 1121 | 30.0000 | 30 | 30 |
| LSTM | 27.9900 | 0.1400 | 23.2706 | 0.0905 | 59.4903 | 0.3152 | 3539.1581 | 37.4494 | 0.5842 | 0.0044 | -7.2703 | 0.2240 | 0.0000 | 0 | 8.7596 | 0.6479 | 0.0043 | 0.0010 | 1489 | 30.0000 | 30 | 30 |
| RNN | 28.4977 | 0.1666 | 23.7468 | 0.1134 | 60.3033 | 0.0201 | 3636.4832 | 2.4246 | 0.5727 | 0.0003 | -7.0707 | 0.3995 | 0.0000 | 0 | 8.2293 | 0.6482 | 0.0030 | 0.0007 | 385 | 28.6667 | 26 | 30 |

The strongest neural family by mean validation MAE is **ANN** (23.0630 Wh). Established Notebook 24 validation MAEs: persistence 26.1642, tuned Random Forest 25.3388, tuned Gradient Boosting 25.8557 Wh. Values use the same 2,959 cutoff timestamps. The report tables expose each run rather than selecting the luckiest seed. Seed standard deviation measures optimization variability, not uncertainty across independent households or periods.

Total training time across all runs: 115.01 seconds; elapsed through report generation: 120.16 seconds. Inference times and parameter counts are in the tables. Training curves and preselected first-two-day plots are retained in the notebook. Train–validation gaps and the stopping epochs suggest possible underfitting or overfitting but do not establish its cause. Compare accuracy with cost and seed stability before preferring a recurrent network; the models use different inputs from the classical benchmarks.

## Warnings and limitations
Recorded training warnings: 0. [] One household, a single chronological validation period, naive timestamps, current-measurement availability and historical weather interpolation limit generalization. Validation is repeatedly used for early stopping and comparing families; its results are exploratory and optimistic. Neural sequence techniques may eventually support research on temporal migraine signals, but these energy results do not demonstrate clinical prediction. No model artifacts were serialized.

## Reproducibility
Python 3.12.10, PyTorch 2.9.1+cpu, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0; fixed seeds 11, 42 and 123. Exact configurations, loss histories and plots are in the notebook.

## Findings

Across three seeds, ANN mean validation MAE is 23.0630 Wh, below persistence (26.1642 Wh) and the tuned random forest (25.3388 Wh); every neural run beats both on this selection partition. Its mean advantage over persistence is 11.85%, and over the forest is 8.98%. The ANN is the lowest-cost and best-MAE neural family here; the added recurrent complexity is not justified by this comparison alone. Most recurrent runs reached the 30-epoch budget, so convergence is not established. Validation MAE is lower than training MAE for every run, which does not by itself show overfitting; periods differ in difficulty. The consistent negative signed errors indicate underprediction on average. Further assessment needs untouched test evaluation and other households, not further selection on validation.
