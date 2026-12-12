# ML learning completion report

Review: 12 December 2026. The learning track is educational and non-clinical. This report inventories implemented and previously executed exercises; it does not certify a clinical model or authorize participant-data access.

## Completed objectives and notebooks

All 19 files below were inspected on this date: every code cell has an execution count and no saved error output. This verifies saved notebook state, not a fresh execution during this documentation review. Open them in a notebook-capable editor.

| # | Notebook | Completed topic |
|---|---|---|
| 01 | `01_exploratory_data_analysis.ipynb` | Wine dimensions, distributions and correlation |
| 02 | `02_logistic_regression.ipynb` | Binary logistic regression and baseline |
| 03 | `03_decision_tree.ipynb` | Tree splits, depth and pruning concepts |
| 04 | `04_random_forest.ipynb` | Bagging, random forests and importance |
| 05 | `05_gradient_boosting.ipynb` | Sequential boosting and learning rates |
| 06 | `06_support_vector_machine.ipynb` | Margins, kernels and nested validation |
| 07 | `07_neural_network_fundamentals.ipynb` | NumPy neuron, gradients and fictional XOR |
| 08 | `08_multilayer_perceptron.ipynb` | Scaled MLP and architecture selection |
| 09 | `09_probability_calibration.ipynb` | Training-fold sigmoid/isotonic calibration |
| 10 | `10_threshold_optimization.ipynb` | Training-derived thresholds and tradeoffs |
| 11 | `11_explainable_ai.ipynb` | Coefficients, importance, PDP and ICE |
| 12 | `12_time_series_fundamentals.ipynb` | Fictional chronology and autocorrelation |
| 13 | `13_temporal_feature_engineering.ipynb` | As-of features, windows and target horizon |
| 14 | `14_temporal_validation_and_forecasting.ipynb` | Purged splits, classical baselines and sequences |
| 15 | `15_pytorch_fundamentals.ipynb` | CPU tensors, autograd and training |
| 16 | `16_recurrent_neural_networks.ipynb` | NumPy forward pass and PyTorch RNN |
| 17 | `17_lstm.ipynb` | LSTM gates and fictional task |
| 18 | `18_gru.ipynb` | GRU gates and fictional task |
| 19 | `19_temporal_deep_learning_comparison.ipynb` | Fictional recurrent and matched-history comparisons |

The implementations in `ml/src/learning` include a dummy baseline, logistic regression, decision tree, random forest, gradient boosting, SVM, a NumPy neuron and small network, scikit-learn MLP and CPU PyTorch RNN/LSTM/GRU. Training-fold pipelines, nested CV, calibration, threshold analysis, explainability, bootstrap summaries, as-of temporal features, purging and masked sequences are illustrated. The separate `ml/src/compete` code is a synthetic-fixture prototype; its real-data CLI remains unconditionally blocked.

## Evidence and methodological limits

- Wine is a bundled non-clinical dataset: 178 rows, 13 features, binary class 0 versus others. The reused 36-row test partition has been inspected repeatedly and is an educational benchmark, not an independent final test.
- Recorded benchmark logistic accuracy was .972; selected tree and forest accuracy .944; MLP .972; SVM 1.000. Training-derived nested CV and exact methodology are in [ML_LEARNING_TRACK.md](ML_LEARNING_TRACK.md). Do not infer clinical accuracy from any of these.
- Fictional XOR learning and numerical gradient checks demonstrate code behavior on examples. A small invented recurrent dependency was learned, but validation also guided early stopping.
- The fictional temporal exercise had 543 eligible and 57 unknown of 600 cutoffs. At threshold .5, recurrent models had zero recall in both future benchmarks; lower validation-selected thresholds increased false alarms. The generator provides an artificial outcome-coverage oracle. These are not migraine performance estimates.
- Normalization, calibration, selection and thresholds have examples with training-derived splits; the existing instructional code must still be adapted and independently reviewed for the eventual dataset and deployment setting. Partial-dependence/importance are not causal; bootstraps of fixed predictions omit fitting and selection uncertainty.
- The recurrent comparison uses the same small validation partition for early stopping and threshold selection, which makes validation estimates optimistic. It compares previously viewed partitions; recent-frequency uses event history beyond the matched sequence inputs. Notebook kernels used unencrypted local TCP on non-sensitive data only.

## Regression inventory

`ml/tests` contains six COMPETE synthetic-safety modules (`test_compete_archive_safety`, `test_compete_ingestion`, `test_compete_local_ingestion`, `test_compete_preprocessing`, `test_compete_readiness`, `test_compete_validation`) and five educational modules (`test_learning_pipeline`, `test_learning_neural`, `test_learning_evaluation_extended`, `test_learning_temporal`, `test_learning_recurrent`). They exercise fictional/in-memory fixtures, split boundaries and existing algorithms; passing does not validate real dataset behavior or clinical safety. See current turn's validation report for exact execution count.

## Environment and reproduction

Verified on 12 December 2026: Python 3.12.10 at `<repository-root>\ml\.venv\Scripts\python.exe`; torch 2.9.1+cpu with CUDA build None and a successful CPU tensor operation. NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, matplotlib 3.11.2, seaborn .13.2, openpyxl 3.1.5, xlrd 2.0.2, xlwt 1.3.0, JupyterLab 4.6.7 and pytest 9.2.0. Installed `pip freeze --all` matched all 119 lock entries; no artifact hashes are supplied. CPU wheel source and rebuild instructions are in `ml/README.md`. PyTorch compatibility on other platforms is unverified.

From the worktree:

    .\ml\.venv\Scripts\python.exe -I -m pytest -q -p no:cacheprovider ml\tests
    .\ml\.venv\Scripts\python.exe -I -m pip check
    git diff --check

Educational experiment commands, only when explicitly desired, are documented in [ML_LEARNING_TRACK.md](ML_LEARNING_TRACK.md), [ML_TEMPORAL_LEARNING.md](ML_TEMPORAL_LEARNING.md) and [ML_RECURRENT_LEARNING.md](ML_RECURRENT_LEARNING.md). This review did not retrain or execute notebooks.

The shortest path to genuine research is to resolve data rights, privacy and practical ingestion constraints for one clearly defined objective—not to add more model architectures. See [ML_ACTUAL_RESEARCH_READINESS.md](ML_ACTUAL_RESEARCH_READINESS.md).