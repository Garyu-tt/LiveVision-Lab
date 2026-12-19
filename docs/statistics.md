# Statistics Engine

`livevision.statistics` uses the Python standard library. It does not need an
LLM API or SciPy. Results are descriptive unless the experimental design supports
the inference being requested. Neither a small p-value nor model confidence can
establish that a video encodes the claimed physical property.

## Observation contract

```python
{"trial_id": "opaque-unique-id", "session_id": "capture-session-id",
 "y_true": 1, "p": 0.73, "latency_ms": 142.5, "abstain": False}
```

`p` is the predicted probability of label 1; truth is binary. `latency_ms` and
`abstain` are optional. Trial and session identifiers are required. Separate
frames, resolutions, codecs and crops from one source recording must retain its
session grouping. Merely giving files different identifiers does not make them
independent. Duplicate trial IDs, nonfinite probabilities, invalid labels and
missing required fields raise `ValueError` rather than silently dropping data.

## API

- `evaluate_trials(trials, threshold=0.5, bins=10, confidence=0.95, iid=False,
  bootstrap_samples=2000, seed=0, confidence_cutoff=None)` reports accuracy,
  balanced accuracy, the majority-class baseline, Brier score, clipped natural-log
  loss, confidence ECE, confusion matrix, latency and uncertainty. All options
  after `trials` are keyword-only.
- `compare_paired(model_trials, human_trials, threshold=0.5,
  bootstrap_samples=2000, confidence=0.95, seed=0, iid=False)` requires exactly
  matching trial IDs, truth and session labels. It reports discordant pairs,
  model-minus-human accuracy and a session bootstrap interval. Encode human hard
  choices as p=0 or p=1 for paired accuracy; do not interpret those as calibrated
  human probabilities.
- `repeat_agreement(repeated_trials, threshold=0.5)` requires `run_id` in every
  row, unique within a trial. It distinguishes exact probability agreement from
  unchanged predicted class, and reports pairwise agreement and probability span.
- `wilson_interval(successes, n, confidence=0.95)` computes a Wilson score
  interval; `binomial_tail(successes, n, p0=0.5)` computes the upper binomial tail.
- `holm_adjust({hypothesis_name: raw_p_value, ...})` returns Holm-adjusted values
  in the original order. Include all prespecified comparisons in the family,
  including failed ones; never select the family after observing results.

## Report fields

The main report contains `n_trials`, `n_sessions`, `accuracy`,
`balanced_accuracy`, `brier_score`, `log_loss`, `ece`, `accuracy_ci`,
`accuracy_ci_method`, `calibration_bins`, `confusion_matrix`, `selective`,
`latency_ms` and `warnings`. Missing/undefined values are `None`, which serializes
to JSON null. `accuracy_ci_method` is `wilson_iid` only for explicit `iid=True`,
otherwise `session_cluster_percentile`. `cluster_bootstrap` contains the separate
accuracy, balanced-accuracy and Brier intervals, replicate count and seed.

## Interpretation and limitations

Class 1 is selected when p >= threshold; the primary threshold must be frozen
before test labels are accessed. Balanced accuracy is the average of sensitivity
and specificity; it is undefined for a single-class sample. A 90% accuracy score
on a 90:10 class split can be matched by always choosing the majority class.

Binary Brier score is the mean squared error (p - y)^2. Log loss uses natural
logarithms and clips the true-class probability to [1e-15, 1 - 1e-15] so reported
JSON remains finite. This clipping is disclosed; it does not change Brier score,
accuracy or the stored raw predictions. ECE uses equal-width confidence bins and
weights each absolute gap between the chosen class's probability and empirical
accuracy by its observation count. Bins include their left edge; the final bin
includes probability 1. ECE is sensitive to bin count and sample size. It is not
a significance test or proof of calibration. Inspect the bin table as well.

All trials remain in primary metrics even if a model abstains. The `selective`
section separately reports coverage and accuracy among accepted predictions.
This prevents removal of uncertain cases from improving the primary accuracy.
Zero accepted predictions means selective accuracy is `None`, never 100%.

The default uncertainty method resamples whole session clusters with replacement,
preserving all within-session outcomes and computing pooled per-trial metrics.
It uses a deterministic seed and percentile intervals. Between-session sampling
uncertainty cannot be estimated from a single session. Fewer than 10 session
clusters triggers an exploratory warning; this is a diagnostic convention, not a
guarantee that 10 clusters is sufficient. Independent sessions and representative
sampling remain the experimenter's responsibility. Unequal session sizes receive
their natural trial weights. Balanced-accuracy bootstrap replicates lacking one
class are excluded from that interval only; the valid count is reported.

`iid=False` suppresses Wilson intervals, binomial tests and exact McNemar p-values.
Set `iid=True` only for documented independent trials/pairs. Binomial testing uses
the null accuracy of 0.5 for fair independent guessing and a one-sided alternative
of higher accuracy. Its validity does not make an imbalanced task a useful test
of discrimination. McNemar conditions on discordant pairs: model-only wins are
tested against Binomial(discordant, 0.5); the two-sided value is twice the smaller
tail, capped at 1. The cluster bootstrap difference remains available when
independent-pair tests are suppressed.

Session confidence intervals are not automatically valid for adaptive stopping,
repeated inspection, choosing the best model on test data or publication of only
favorable subgroups. Freeze the primary endpoint, sample size, preprocessing and
comparison family before the locked test set. Synthetic pipeline checks and
retrospective external recordings must remain separate from prospective physical
evidence. Human comparison requires actual blinded human decisions on the same
trials; no human baseline is inferred from model results.

Latency covers supplied timings only. Report missing values and the measurement
boundary (including/excluding decoding, model load, warmup and transfers) alongside
the results. Repeated probability agreement records exact float equality; it is
distinct from bitwise reproducibility of decoded media or model artifacts.

## Verification

Run `python -m unittest discover -s tests -p test_statistics.py -v` from the
repository root. Fixtures include exact small binomial probabilities, Wilson
bounds, known Brier/log-loss/ECE values, paired discordance, imbalanced labels,
cluster preservation, missing-pair rejection and abstention integrity. These are
tests of the statistics implementation, not physical experimental results.
