# Wine learning track

This track uses the scikit-learn bundled Wine dataset, not migraine or patient data. No extra dataset download, clinical claim, product integration, or saved model is involved.

Run from the repository:

    cd <repository-root>\ml
    .\.venv\Scripts\python.exe -m src.learning.evaluate

To view the executed notebooks without a server, open the .ipynb files with an installed notebook-capable editor. For an interactive local JupyterLab session when the user chooses to start one:

    .\.venv\Scripts\python.exe -m jupyterlab

JupyterLab is a network listener; start it only when desired, keep its authentication enabled, use loopback, and stop it with Ctrl+C. The notebooks were executed via nbclient with a local kernel and no Jupyter server. The notebook kernel communicates over local TCP and warned that this communication was unencrypted; use only non-sensitive Wine inputs in this setup.

## Reproducible exercise

The label is 1 for original Wine class 0 and 0 otherwise. The split is stratified 80:20 with random seed 42. A prior-probability DummyClassifier supplies a majority-class baseline. Five-fold stratified cross-validation runs on training data only; logistic regression uses StandardScaler inside a Pipeline, so each fold fits scaling on its own training partition. The fixed setup is then fit on all training data and evaluated once on the held-out test set. Coefficients are associations on standardized features, not causal effects.

Report accuracy, precision, recall, F1, ROC-AUC, confusion matrix and average precision. Average precision is the non-interpolated weighted precision-recall summary from sklearn, not trapezoidal PR curve area. ROC and precision-recall curves describe thresholds; do not use the test set for model or threshold tuning. The EDA notebook describes the entire public Wine dataset, so its plots must not drive claims of untouched model selection; for a future research study, reserve the test set before exploratory model decisions.

A single small split is educational and not evidence of generalizable performance. For future migraine research, transfer the workflow only after data rights, ethics, privacy, real label definitions and data quality are resolved. Use participant-separated or temporal validation appropriate to the data, ensure predictors predate outcomes, evaluate calibration and uncertainty, and independently assess clinical validity before any clinical use. The blocked COMPETE ingestion remains blocked.
## Decision Tree and Random Forest

Run from the ML directory:

    .\.venv\Scripts\python.exe -m src.learning.trees

The comparison reuses the Wine split and baseline/logistic models. A bounded five-fold training-only grid searches tree depth {2, 3, unrestricted} and leaf size {1, 3}; the 60-tree forest searches depth {3, unrestricted} and leaf size {1, 3}. Both use seed 42 and one worker. Forest out-of-bag accuracy estimates prediction on training rows omitted from each bootstrap sample; it is training-derived and is not independent validation.

The selected tree used depth 2, leaf 1; the forest used depth 3, leaf 1. Five-fold training CV accuracies (mean ± population standard deviation) were baseline 0.669 ± 0.011, logistic 0.972 ± 0.027, tree 0.958 ± 0.051 and forest 0.993 ± 0.014. Tree and forest scores reuse the same folds for parameter selection and scoring and are selection-biased, not nested-CV estimates. The holdout was inspected in the previous phase and is only an educational benchmark, not a pristine final test.

Held-out accuracy / precision / recall / F1 / ROC-AUC / average precision were: baseline 0.667 / 0 / 0 / 0 / 0.500 / 0.333; logistic 0.972 / 0.923 / 1.000 / 0.960 / 1.000 / 1.000; tree 0.944 / 0.917 / 0.917 / 0.917 / 0.901 / 0.868; forest 0.944 / 0.917 / 0.917 / 0.917 / 0.997 / 0.994. Matrices in actual-row, predicted-column order [0, 1] are baseline [[24,0],[12,0]], logistic [[23,1],[0,12]], tree and forest each [[23,1],[1,11]]. Do not select a model from this benchmark alone.

Unrestricted tree fold training accuracy averaged 1.000 versus validation 0.937; depth 2 averaged 0.988 versus 0.958. This suggests overfitting for the unrestricted tree in these folds, not a universal conclusion. A tree partitions data using feature thresholds; Gini and entropy measure impurity, and information gain is the parent impurity less weighted child impurity. Depth and leaf constraints are pre-pruning; cost-complexity pruning is a possible post-pruning method but was not searched. Bagging combines bootstrap-trained trees; random feature subsets decorrelate them and can reduce variance. Tree inputs do not require scaling.

Proline and flavanoids led tree impurity importance; flavanoids and proline led forest impurity importance. A separate validation subset drawn from training ranked proline and flavanoids highest by permutation accuracy drop. Impurity importance can favor continuous or high-cardinality features; correlated substitutes can dilute permutation importance. Neither implies causality. Small samples and using one validation partition limit interpretation. See the executed decision-tree and random-forest notebooks for diagrams, ROC and precision-recall curves, confusion matrices and comparison plots.

For eventual migraine research, only transfer techniques after permissions, outcome timing, participant-separated or temporal validation, external validation, calibration and uncertainty review. Wine scores do not establish clinical suitability.

## Gradient boosting and SVM; nested validation

From the ML directory run:

    .\.venv\Scripts\python.exe -m src.learning.advanced

GradientBoostingClassifier adds weak trees sequentially to approximate negative loss gradients. Learning rate, estimator count and depth limit flexibility; its training-only grid uses rates {0.05, 0.1}, counts {40, 80} and depths {1, 2}. A staged chart uses a validation partition drawn only from training to show learning-rate effects. This is distinct from bagging, which independently averages bootstrap-trained trees.

The SVM pipeline fits StandardScaler inside each fold, then SVC. Conditional grids tune C for linear and RBF kernels and gamma only for RBF. C controls soft-margin tradeoffs; gamma controls RBF distance sensitivity. Decision-function scores support ROC-AUC and average precision but are not probabilities. No calibration or probability estimates are used.

Nested three-fold outer CV runs solely on the original training partition; each searched model has a separate three-fold inner grid on that outer training fold. Dummy and logistic have no hyperparameter search and use outer CV. The ordinary search CV runs on the complete training partition and is optimistic after selection. The original held-out set was previously inspected and is an educational benchmark, not untouched validation. All figures are non-clinical Wine results.

| Model | Training accuracy | Search CV accuracy | Nested accuracy mean ± SD | Benchmark accuracy / precision / recall / F1 / ROC-AUC / average precision |
|---|---:|---:|---:|---|
| Dummy | .669 | — | .669 ± .009 | .667 / 0 / 0 / 0 / .500 / .333 |
| Logistic | 1.000 | — | .979 ± .0002 | .972 / .923 / 1 / .960 / 1 / 1 |
| Tree | 1.000 | .958 | .951 ± .026 | .944 / .917 / .917 / .917 / .938 / .868 |
| Forest | 1.000 | .993 | .986 ± .010 | .944 / .917 / .917 / .917 / .997 / .994 |
| Boosting | 1.000 | .993 | .972 ± .010 | .944 / .917 / .917 / .917 / .988 / .976 |
| SVM | 1.000 | .993 | .979 ± .0002 | 1 / 1 / 1 / 1 / 1 / 1 |

Search selected boosting rate .05, depth 2, 80 estimators; SVM RBF, C=1 and gamma=scale. Three-fold search now selects an unrestricted tree with leaf 1; this differs from the earlier five-fold result because fold configuration changed. The forest selected depth 3 and leaf 1. Confusion matrices in [0,1] actual-row/prediction-column order: dummy [[24,0],[12,0]]; logistic [[23,1],[0,12]]; tree, forest and boosting each [[23,1],[1,11]]; SVM [[24,0],[0,12]].

Nested CV reduces selection leakage but three folds on this small dataset provide limited precision. The benchmark has been seen repeatedly. Do not claim a winner or apply Wine scores to migraine. If relevant data become authorized later, independently define pre-outcome features, appropriate participant/time splits, calibration, external validation and privacy safeguards before research or clinical claims.

## Neural network fundamentals and Wine MLP

Run from the ML directory:

    .\.venv\Scripts\python.exe -m src.learning.neural

The NumPy neuron computes z=XW+b, sigmoid(z), stable binary cross-entropy mean(logaddexp(0,z)-y*z), and full-batch gradient descent. The tiny 2–4–1 network uses tanh hidden units, sigmoid output and chain-rule backpropagation. On the fictional XOR data it learned [0,1,1,0]; loss fell from 0.734886 to 0.000369 after 6,000 updates. Maximum absolute centered finite-difference gradient errors were 6.21e-11 for the neuron and 6.26e-11 for the network. This confirms these local mathematical checks, not clinical correctness.

The Wine MLP uses a StandardScaler inside each pipeline fold, L-BFGS optimization, max_iter 800, alpha .01, seed 42 and no early stopping. The inner three-fold training grid compares hidden layers (8,), (16,), (16,8); architecture means were .99291, .99306, .98596 respectively. The selected architecture was (16,). Three-fold outer nested-CV accuracy was .97887 ± .00021; search CV was .99306; training accuracy was 1.0. The previously inspected benchmark accuracy/precision/recall/F1/ROC-AUC/average precision was .97222/.92308/1/.96/1/1, with confusion matrix [[23,1],[0,12]]. No convergence warning appeared in the recorded run; warnings remain enabled. L-BFGS is a quasi-Newton optimizer; it does not use mini-batch/Adam training or expose a per-epoch loss curve here. The fictional NumPy plot illustrates loss and learning rates.

Activation functions add nonlinear transformations. Forward propagation computes predictions, and backpropagation computes the chain of partial derivatives. Gradient descent uses all observations per update; stochastic and mini-batch gradient descent use subsets; Adam adapts steps using running moments. Regularization constrains model complexity; early stopping, if used, must draw validation solely from a training fold. The notebooks demonstrate these ideas and compare ROC, precision-recall, architectures and all seven models.

The reused benchmark is not an independent final validation set. Nested CV reduces selection leakage but 142 training samples and three folds yield uncertain estimates. Neural networks are not automatically superior to simpler models on small tabular datasets; they can overfit and require validation and tuning. Wine and fictional XOR results do not establish migraine or clinical performance.

## Advanced evaluation, calibration and explanations

Run from the ML directory:

    .\.venv\Scripts\python.exe -m src.learning.evaluation_extended

This is non-clinical Wine data. Sensitivity and specificity use class predictions; false-negative and false-positive rates are their complements. Balanced accuracy averages sensitivity and specificity, and Matthews correlation coefficient summarizes all four confusion-matrix cells. ROC-AUC and average precision use continuous ranking scores. Brier score and log loss require probabilities; raw SVM decision scores are never treated as probabilities.

Sigmoid and isotonic CalibratedClassifierCV models for fixed logistic, forest and SVM examples are evaluated by outer training-partition out-of-fold probabilities; calibration is fitted inside each outer training fold. There is no hyperparameter search in this calibration exercise. Five equally spaced reliability bins report sample counts; small counts are unstable. Isotonic is flexible and especially at risk of overfitting small samples. Training OOF Brier / log loss: logistic sigmoid .02674/.12345, logistic isotonic .01675/.05154, forest sigmoid .03414/.15324, forest isotonic .01499/.04626, SVM sigmoid .01433/.08906, SVM isotonic .00753/.02884. These are not proof that calibration will help new data.

Five-bin sample counts in the same order are [84,9,6,9,34], [92,1,2,4,43], [81,10,10,8,33], [90,4,2,0,46], [91,5,1,7,38], [95,1,0,0,46]. Calibration plots, Brier and log-loss comparisons are in notebook 09.

Thresholds are chosen from training OOF probabilities, with deterministic higher-threshold tie-breaking. Notebook 10 uses uncalibrated logistic OOF probabilities: default .5, F1 .52083, Youden J .52083, sensitivity constraint >= .9 .74994, and illustrative FP cost 1 / FN cost 3 .52083. No feasible constrained threshold returns None. These values are not clinical recommendations. For an estimate of the selection procedure, each outer fold repeats threshold selection using only inner OOF predictions from that outer training fold; F1 thresholds were .49446, .51642 and .42724. The reporting CLI also shows a distinct sigmoid-calibrated example, so its numeric thresholds differ.

Forest and tree impurity importance, training-derived validation permutation importance, partial dependence and ICE are available. Correlated features can obscure permutation effects and produce implausible partial-dependence combinations; importance is not causality. Logistic local contributions are coefficient times standardized feature values; their sum plus intercept is checked against the decision-function log-odds. SHAP and LIME are related explanation concepts, not installed or implemented.

For 500 deterministic bootstrap resamples of fixed logistic predictions on the previously inspected Wine benchmark, accuracy percentile interval was [.9167, 1.0] and ROC-AUC interval approximately [1.0, 1.0], with 500 valid replicates each. These intervals condition on the fitted model and fixed predictions; they do not capture model training or model selection uncertainty. Future longitudinal migraine research would require appropriate participant-level and/or temporal resampling. Never transfer Wine results, thresholds or uncertainty to clinical use.

Phase 7G-L adds a fictional temporal feature, purged evaluation and sequence exercise. See ML_TEMPORAL_LEARNING.md; its figures and metrics are not clinical forecasts.

Phase 7H-L adds CPU-only fictional RNN, LSTM and GRU learning. See ML_RECURRENT_LEARNING.md for methodology, results and limitations; these are not migraine forecasts.
