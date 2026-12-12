# Recurrent learning on fictional sequences

This CPU-only educational exercise uses generic fictional data, not migraine records. It does not establish clinical forecasting performance. Reproduce from the ML directory:

    .\.venv\Scripts\python.exe -m src.learning.recurrent

The environment uses PyTorch 2.9.1+cpu. No model is saved. The 15–19 notebooks ran locally without a Jupyter server; their kernels warned that their local TCP transport was unencrypted and contained fictional data only.

## Fundamentals and mechanics

A tensor has shape, dtype and device; autograd records operations and applies the chain rule. nn.Module defines parameters and forward computations. DataLoader supplies batches; gradients accumulate until zero_grad. Training uses BCEWithLogitsLoss on raw logits (its internal sigmoid is numerically stable), Adam, gradient clipping, and bounded epochs. Evaluation calls eval and inference_mode. Seeds and deterministic algorithms are enabled with one CPU thread, but different hardware or versions can still differ.

A vanilla RNN applies h_t=tanh(x_t W_x+h_(t−1) W_h+b), with shared weights over time. Backpropagation through time can yield vanishing/exploding gradients. LSTM gates implement c_t=f_t*c_(t−1)+i_t*g_t and h_t=o_t*tanh(c_t); f/i/o are forget/input/output gates and g is a candidate. GRU reset and update gates combine a candidate with the prior hidden state, without a separate LSTM cell state. A made-up LSTM update f=.8, previous c=.4, i=.3, candidate=.5 gives c=.47; o=.7 gives h≈.3067.

A fictional dependency stores a sign only at the first slot and predicts its sign after later slots. The RNN, LSTM and GRU notebooks each achieved 100% on their toy validation samples, which were also used for early stopping. This does not validate forecasting. For input width 2 and hidden width 8, parameter counts are RNN 105, LSTM 393, GRU 297.

## Sequence and evaluation

The Phase 7G generator and as-of builder are unchanged. Seven UTC daily slots form the default; 14 and 30 are supported and tested but not tuned in the comparison. Each slot contains a normalized value and explicit observation mask. Missing values are zero placeholders plus mask 0, not observed zeros. Normalizer mean/std use observed training slots only; no held-out values are used. Each recurrent forward starts with a fresh hidden state.

Cutoff horizons, missing outcome coverage and revision availability follow Phase 7G. Training has 232 eligible periods (30 positive/202 negative), validation 57 (6/51), known-entity future benchmark 75 (11/64), unseen-entity future benchmark 35 (4/31). There are 543 eligible and 57 unknown of 600 total cutoffs, with zero ongoing in this seed. The latter two partitions were previously inspected and are educational benchmarks.

The models are fixed beforehand, without architecture or calibration tuning. Early stopping and F1 or >=.9 sensitivity thresholds use the earlier 57-row validation partition; using the same partition for both makes validation performance optimistic. Test and unseen partitions never choose thresholds or normalization. Recurrent models use unweighted BCE; class weighting, which could alter calibration, was not applied. Probability calibration is not established. All recurrent models train on 7-slot value+mask sequences; matched logistic, forest and boosting receive the same sequence flattened. Recent-event frequency additionally has event-history inputs, so information is not identical. The original Phase 7G feature-based results remain separate.

## Fictional benchmark observations

At threshold .5 every recurrent model had zero recall: known benchmark accuracy .853, specificity 1, balanced accuracy .5, confusion [[64,0],[11,0]]; unseen accuracy .886, confusion [[31,0],[4,0]]. Undefined precision is None, not zero. Known / unseen ROC-AUC: RNN .577/.250, LSTM .592/.500, GRU .615/.395. The low prevalence means predictions below .5 can yield high accuracy and zero recall. Weak ranking and tiny samples may also matter; these results do not prove why the signal is weak or whether probabilities are calibrated.

Thresholds selected for validation F1 were RNN .10790, LSTM .11665 and GRU .09027. On the later known benchmark they gave recall .273/.545/.818 and false alarms per eligible period .160/.253/.560 respectively; their ROC-AUC values did not change. Sensitivity-constrained thresholds were .10485/.11631/.09027 and did not guarantee .9 sensitivity on future or unseen examples. Ranking and threshold-dependent decisions are distinct.

Matched-history classical benchmark ROC-AUC known/unseen: prevalence .500/.500, logistic .401/.645, forest .366/.593, boosting .416/.613. Recent-frequency, with its additional event-history feature, was .602/.460. The executed comparison notebook and command include complete per-model accuracy, precision, recall, F1, specificity, balanced accuracy, ROC-AUC, average precision, Brier, false alarms, thresholds and confusion matrices for all partitions.

One local run measured recurrent training times approximately 1.13s / 1.21s / 1.47s for RNN/LSTM/GRU; timings vary by load and include training loop overhead. Tiny samples, repeated training windows, missingness and simplistic labels limit all comparisons. Recurrent models may not outperform simpler models on sparse, small or weakly predictive data. Real migraine research requires authorized data, verified temporal availability and outcome coverage, participant/time separation, calibration and external validation, privacy review and clinical assessment.