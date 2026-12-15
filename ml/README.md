# MigraMind machine-learning research

This independent research workspace covers nonclinical benchmark classification, fictional time-series exercises and real appliance-energy forecasting. It does **not** establish migraine prediction accuracy or use actual migraine participant records. Energy experiments use Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), CC BY 4.0. No energy model is served by the application.

## Notebook index

| No. | Notebook | Purpose | Data category |
| --- | --- | --- | --- |
| 01 | [Exploratory data analysis](notebooks/01_exploratory_data_analysis.ipynb) | Describe distributions, correlations and missingness | Bundled Wine benchmark |
| 02 | [Logistic regression](notebooks/02_logistic_regression.ipynb) | Train and evaluate a classification baseline | Wine |
| 03 | [Decision tree](notebooks/03_decision_tree.ipynb) | Tree complexity and classification | Wine |
| 04 | [Random forest](notebooks/04_random_forest.ipynb) | Ensemble tuning and feature importance | Wine |
| 05 | [Gradient boosting](notebooks/05_gradient_boosting.ipynb) | Sequential ensemble classification | Wine |
| 06 | [Support vector machine](notebooks/06_support_vector_machine.ipynb) | Margins, kernels and nested evaluation | Wine |
| 07 | [Neural-network fundamentals](notebooks/07_neural_network_fundamentals.ipynb) | Activations, gradients and XOR | Fictional examples |
| 08 | [Multilayer perceptron](notebooks/08_multilayer_perceptron.ipynb) | Neural classification and model selection | Wine |
| 09 | [Probability calibration](notebooks/09_probability_calibration.ipynb) | Reliability and calibration uncertainty | Wine |
| 10 | [Threshold optimization](notebooks/10_threshold_optimization.ipynb) | Sensitivity, precision and decision thresholds | Wine |
| 11 | [Explainable AI](notebooks/11_explainable_ai.ipynb) | Global and local model interpretation | Wine |
| 12 | [Time-series fundamentals](notebooks/12_time_series_fundamentals.ipynb) | Chronology, resampling and autocorrelation | Fictional time series |
| 13 | [Temporal feature engineering](notebooks/13_temporal_feature_engineering.ipynb) | Trailing features and point-in-time correctness | Fictional time series |
| 14 | [Temporal validation and forecasting](notebooks/14_temporal_validation_and_forecasting.ipynb) | Purging, walk-forward and leakage | Fictional time series |
| 15 | [PyTorch fundamentals](notebooks/15_pytorch_fundamentals.ipynb) | Tensors and training fundamentals | Fictional examples |
| 16 | [Recurrent neural networks](notebooks/16_recurrent_neural_networks.ipynb) | Sequential hidden-state processing | Fictional sequences |
| 17 | [LSTM](notebooks/17_lstm.ipynb) | Gated memory in sequence modeling | Fictional sequences |
| 18 | [GRU](notebooks/18_gru.ipynb) | Gated recurrent sequence modeling | Fictional sequences |
| 19 | [Temporal deep-learning comparison](notebooks/19_temporal_deep_learning_comparison.ipynb) | Compare fictional temporal classifiers | Fictional sequences |
| 20 | [Energy dataset understanding](notebooks/20_energy_dataset_understanding.ipynb) | Inspect real dataset and data quality | Actual UCI energy |
| 21 | [Energy feature engineering](notebooks/21_energy_forecasting_feature_engineering.ipynb) | Causal lags, rolling windows and chronological boundaries | Actual UCI energy |
| 22 | [Energy preprocessing](notebooks/22_energy_forecasting_preprocessing.ipynb) | Training-only scaling and leakage checks | Actual UCI energy |
| 23 | [Classical energy ML](notebooks/23_energy_classical_machine_learning.ipynb) | Baselines and classical regression | Actual UCI energy |
| 24 | [Hyperparameter optimization](notebooks/24_energy_hyperparameter_optimization.ipynb) | Expanding-window CV, tuning and validation uncertainty | Actual UCI energy |
| 25 | [Energy deep learning](notebooks/25_energy_deep_learning.ipynb) | ANN, RNN, LSTM and GRU across seeds | Actual UCI energy |
| 26 | [Attention and explainability](notebooks/26_energy_attention_and_explainability.ipynb) | Transformer, permutation and temporal sensitivity | Actual UCI energy |
| 27 | [Final model evaluation](notebooks/27_energy_final_model_evaluation.ipynb) | Frozen candidates, delayed availability and held-out test | Actual UCI energy |
| 28 | [Migraine research transferability](notebooks/28_migraine_research_transferability.ipynb) | Synthesize evidence and propose future migraine research | Existing aggregates and conceptual design |

## Frozen energy results

The source contains **19,735** ten-minute observations from one home. After feature warm-up and boundary exclusions, there are **13,796 training**, **2,959 validation** and **2,960 common held-out test** examples. Models predict the next interval in Wh, assuming the current measurement is available at the cutoff. The [frozen protocol](reports/27_energy_evaluation_protocol.md) was recorded before held-out scoring; the [report](reports/27_energy_final_model_evaluation.md) contains all metrics and seed results.

| Approach | Validation MAE (Wh) | Held-out MAE (Wh) | Held-out RMSE (Wh) |
| --- | ---: | ---: | ---: |
| Historical mean | 53.9553 | 52.8117 | 90.9038 |
| Persistence | 26.1642 | 26.7466 | 66.8482 |
| Seasonal naive 24h | 53.3153 | 52.5068 | 109.4918 |
| Ridge | 27.4487 | 27.2305 | 60.1380 |
| Lasso | 26.7853 | 26.3290 | 61.1766 |
| Decision tree | 26.0957 | 26.3119 | 60.2619 |
| Random forest | 25.3388 | 25.4285 | 58.7783 |
| Gradient boosting | 25.8557 | 25.5179 | 58.6341 |
| ANN ensemble | 22.9070 | **23.3554** | 60.1980 |
| RNN ensemble | 23.6675 | 24.2580 | 61.1878 |
| LSTM ensemble | 23.2223 | 23.8192 | 60.5496 |
| GRU ensemble | 23.2302 | 23.8544 | 60.5764 |
| Transformer ensemble | 23.6018 | 23.9063 | 61.3187 |

The preselected ANN ensemble had the lowest observed test MAE, **12.68%** below persistence. Neural rows are equal-weight prediction ensembles across seeds 11, 42 and 123, not mean per-seed metrics. Gradient boosting and random forest had lower test RMSE; the forest had fewer errors above 300 Wh. The 144-observation paired block-bootstrap interval for ANN MAE improvement over persistence was [2.4224, 4.2585] Wh. The test is one later period from one home, not independent evidence for other households or migraine.

Chronological boundaries exclude training targets crossing later cutoffs; temporal CV uses expanding windows and fold-local preprocessing. Scalers fit training only, and sequence normalization counts each eligible training-history timestamp once. Validation selected configurations and neural early-stopping checkpoints; test results did not trigger retuning. Delaying the latest measurement to t − 10 minutes increased ANN validation MAE from 22.9070 to 29.8573 Wh on common cutoffs. Error subgroups are retrospective; permutation, occlusion and attention weights are sensitivity analyses, not causal explanations.

## Environment and data access

The following documents a dedicated Windows PowerShell environment and was **not reinstalled in this documentation phase**. Historical experiments used Python 3.12.10 and PyTorch 2.9.1+cpu; platform wheel availability may differ. Do not overwrite an existing environment or install into the application environment.

```powershell
if (Test-Path ml/.venv) { throw 'Preserve the existing research environment' }
py -3.12 -m venv ml/.venv
./ml/.venv/Scripts/python -m pip install --no-deps --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
./ml/.venv/Scripts/python -m pip install -r ml/requirements-lock.txt
./ml/.venv/Scripts/python -m pip check
./ml/.venv/Scripts/python -m jupyter lab
```

Run Jupyter from repository root and select the dedicated `ml/.venv` kernel; register/select a local ipykernel if required. Several notebooks assert the working directory and environment. Download the UCI archive separately from the [dataset source](https://doi.org/10.24432/C5VC8G), retain it outside Git and set `ENERGY_DATASET_ZIP` to its ZIP path. The historical archive was not authenticated against a publisher checksum. Earlier notebooks may require their own fictional or bundled inputs; inspect each before execution. Re-execution can be expensive and Notebook 27 scores the reserved test, so do not repeatedly rerun it for model selection.

COMPETE treatment-response research and future longitudinal migraine forecasting are separate tracks with unresolved access, privacy, consent and ethics requirements. No participant-level files were accessed for this research. See [data governance](../docs/ML_DATA_GOVERNANCE.md) and [transferability](reports/28_migraine_research_transferability.md); organizational paths do not authorize data collection or reuse.
