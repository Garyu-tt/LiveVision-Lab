"""Dependency-free statistics; a frame is not an independent experiment."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from numbers import Real
from statistics import NormalDist
from typing import Any, Iterable, Mapping, Sequence


def _number(value: Any, name: str, low: float | None = None,
            high: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    if low is not None and result < low:
        raise ValueError(f"{name} must be >= {low}")
    if high is not None and result > high:
        raise ValueError(f"{name} must be <= {high}")
    return result


def evaluate_trials(trials: Iterable[Mapping[str, Any]], *, threshold: float = 0.5,
                    bins: int = 10, confidence: float = 0.95, iid: bool = False,
                    bootstrap_samples: int = 2000, seed: int = 0,
                    confidence_cutoff: float | None = None) -> dict[str, Any]:
    """Score all trials, plus clearly supplementary selective-prediction stats.

    p is P(y=1); class 1 is chosen at or above threshold. ECE bins the assigned
    probability of the chosen class and its observed correctness. Abstention
    never removes a trial from primary metrics. Session bootstrap resamples
    whole clusters; Wilson/binomial inference requires explicit iid=True.
    """
    rows = validate_trials(trials)
    threshold = _threshold(threshold)
    confidence = _confidence(confidence)
    bins = _integer(bins, "bins", 1)
    bootstrap_samples = _integer(bootstrap_samples, "bootstrap_samples")
    _integer(seed, "seed")
    if not isinstance(iid, bool):
        raise ValueError("iid must be an explicit boolean")
    if confidence_cutoff is not None:
        confidence_cutoff = _number(confidence_cutoff, "confidence_cutoff", 0.5, 1)
    n = len(rows)
    positives = sum(row["y_true"] for row in rows)
    predictions = [int(row["p"] >= threshold) for row in rows]
    correct = [int(prediction == row["y_true"]) for row, prediction in zip(rows, predictions)]
    tp = sum(row["y_true"] == 1 and pred == 1 for row, pred in zip(rows, predictions))
    tn = sum(row["y_true"] == 0 and pred == 0 for row, pred in zip(rows, predictions))
    chosen_confidences = [row["p"] if pred else 1 - row["p"]
                          for row, pred in zip(rows, predictions)]
    calibration: list[dict[str, Any]] = []
    ece = 0.0
    for bin_index in range(bins):
        indices = [i for i, value in enumerate(chosen_confidences)
                   if min(int(value * bins), bins - 1) == bin_index]
        count = len(indices)
        mean_confidence = math.fsum(chosen_confidences[i] for i in indices) / count if count else None
        accuracy = sum(correct[i] for i in indices) / count if count else None
        gap = abs(mean_confidence - accuracy) if count else None
        if count:
            ece += count * gap / n
        calibration.append({"lower": bin_index / bins, "upper": (bin_index + 1) / bins,
                            "count": count, "mean_confidence": mean_confidence,
                            "accuracy": accuracy, "absolute_gap": gap})
    accepted = [i for i, row in enumerate(rows)
                if not row.get("abstain", False)
                and (confidence_cutoff is None or chosen_confidences[i] >= confidence_cutoff)]
    latency = [row["latency_ms"] for row in rows if row.get("latency_ms") is not None]
    n_sessions = len({row["session_id"] for row in rows})
    warnings = []
    if not iid:
        warnings.append("IID independence was not asserted: binomial p-value and Wilson interval are suppressed.")
    if n_sessions < 10:
        warnings.append("Fewer than 10 independent session clusters: cluster uncertainty estimates are exploratory and may be unstable.")
    if n_sessions < 2:
        warnings.append("A single session cannot estimate between-session uncertainty; cluster intervals are unavailable.")
    if positives in (0, n):
        warnings.append("Only one label is present: balanced accuracy is undefined and discrimination cannot be established.")
    elif positives * 2 != n:
        warnings.append("Classes are imbalanced; compare balanced accuracy and the majority-class baseline, not accuracy alone.")
    if any(row["p"] in (0, 1) for row in rows):
        warnings.append("Log loss clips probabilities at 1e-15 and 1 - 1e-15; raw probabilities remain unchanged for other scores.")
    losses = [-math.log(max(1e-15, min(1 - 1e-15, row["p"] if row["y_true"] else 1 - row["p"])))
              for row in rows]
    bootstrap = _bootstrap(rows, threshold, bootstrap_samples, confidence, seed)
    wilson = wilson_interval(sum(correct), n, confidence) if iid else None
    return {
        "n_trials": n, "n_sessions": n_sessions,
        "label_counts": {"0": n - positives, "1": positives},
        "threshold": threshold, "n_correct": sum(correct),
        "accuracy": sum(correct) / n,
        "balanced_accuracy": (tp / positives + tn / (n - positives)) / 2 if 0 < positives < n else None,
        "majority_class_accuracy": max(positives, n - positives) / n,
        "chance_accuracy_fair_independent_guess": 0.5,
        "brier_score": math.fsum((row["p"] - row["y_true"]) ** 2 for row in rows) / n,
        "log_loss": math.fsum(losses) / n, "log_loss_clip": 1e-15,
        "ece": ece, "ece_definition": "chosen_class_confidence_vs_correctness",
        "calibration_bins": calibration,
        "confusion_matrix": {"tn": tn, "fp": n - positives - tn, "fn": positives - tp, "tp": tp},
        "iid_asserted": iid, "wilson_accuracy_ci": wilson,
        "accuracy_ci": wilson if iid else bootstrap["accuracy_ci"],
        "accuracy_ci_method": "wilson_iid" if iid else "session_cluster_percentile",
        "binomial_test": {"p_value": binomial_tail(sum(correct), n), "null_accuracy": 0.5,
                          "alternative": "greater", "unit": "independent_trial"} if iid else None,
        "cluster_bootstrap": bootstrap,
        "selective": {"supplementary_only": True, "confidence_cutoff": confidence_cutoff,
                      "accepted": len(accepted), "abstained": n - len(accepted),
                      "coverage": len(accepted) / n,
                      "accuracy": sum(correct[i] for i in accepted) / len(accepted) if accepted else None},
        "latency_ms": {"observed": len(latency), "missing": n - len(latency),
                       "mean": math.fsum(latency) / len(latency) if latency else None,
                       "p50": _quantile(latency, 0.5) if latency else None,
                       "p95": _quantile(latency, 0.95) if latency else None,
                       "max": max(latency) if latency else None},
        "warnings": warnings,
    }


def compare_paired(model_trials: Iterable[Mapping[str, Any]],
                   human_trials: Iterable[Mapping[str, Any]], *,
                   threshold: float = 0.5, bootstrap_samples: int = 2000,
                   confidence: float = 0.95, seed: int = 0,
                   iid: bool = False) -> dict[str, Any]:
    """Compare paired predictions without silently dropping unmatched trials.

    McNemar's test assumes independent pairs: p-values are suppressed by default.
    Encode human hard choices as p=0/1 when needed, but do not interpret those as
    calibrated probabilities. Pair truth and session must match exactly.
    """
    model = {row["trial_id"]: row for row in validate_trials(model_trials)}
    human = {row["trial_id"]: row for row in validate_trials(human_trials)}
    threshold = _threshold(threshold)
    confidence = _confidence(confidence)
    bootstrap_samples = _integer(bootstrap_samples, "bootstrap_samples")
    _integer(seed, "seed")
    if not isinstance(iid, bool):
        raise ValueError("iid must be an explicit boolean")
    if model.keys() != human.keys():
        raise ValueError("paired trial ID sets differ; do not silently intersect or drop missing predictions")
    groups: dict[str, list[int]] = defaultdict(list)
    wins = losses = both_correct = both_wrong = 0
    for trial_id in sorted(model):
        m, h = model[trial_id], human[trial_id]
        if m["y_true"] != h["y_true"] or m["session_id"] != h["session_id"]:
            raise ValueError(f"paired truth/session mismatch for {trial_id}")
        m_correct = int((m["p"] >= threshold) == m["y_true"])
        h_correct = int((h["p"] >= threshold) == h["y_true"])
        wins += m_correct and not h_correct
        losses += h_correct and not m_correct
        both_correct += m_correct and h_correct
        both_wrong += not m_correct and not h_correct
        groups[m["session_id"]].append(m_correct - h_correct)
    discordant = wins + losses
    greater = binomial_tail(wins, discordant) if discordant else 1.0
    two_sided = min(1.0, 2 * binomial_tail(max(wins, losses), discordant)) if discordant else 1.0
    differences: list[float] = []
    totals = [(len(groups[name]), sum(groups[name])) for name in sorted(groups)]
    if len(totals) >= 2 and bootstrap_samples:
        random_state = random.Random(seed)
        for _ in range(bootstrap_samples):
            draw = [totals[random_state.randrange(len(totals))] for _ in totals]
            differences.append(sum(item[1] for item in draw) / sum(item[0] for item in draw))
    warnings = []
    if not iid:
        warnings.append("Independent pairs were not asserted: McNemar p-values are suppressed.")
    if len(groups) < 10:
        warnings.append("Fewer than 10 independent session clusters: paired difference interval is exploratory.")
    return {"n_pairs": len(model), "n_sessions": len(groups),
            "model_only_correct": wins, "human_only_correct": losses,
            "both_correct": both_correct, "both_wrong": both_wrong,
            "accuracy_difference_model_minus_human": (wins - losses) / len(model),
            "iid_asserted": iid,
            "mcnemar_exact": {"p_model_greater": greater, "p_two_sided": two_sided,
                              "discordant_pairs": discordant} if iid else None,
            "cluster_bootstrap_difference_ci": _interval(differences, confidence),
            "bootstrap_samples": bootstrap_samples, "seed": seed,
            "confidence": confidence, "warnings": warnings}


def repeat_agreement(repeated_trials: Iterable[Mapping[str, Any]], *,
                     threshold: float = 0.5) -> dict[str, Any]:
    """Exact repeated probability/class agreement for identical trial IDs.

    Each row needs run_id, unique within a trial. Truth and session must agree
    across runs. Exact probability equality has no hidden tolerance.
    """
    rows = validate_trials(repeated_trials, unique_ids=False)
    threshold = _threshold(threshold)
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for row in rows:
        run_id = _identifier(row.get("run_id"), "run_id")
        key = (row["trial_id"], run_id)
        if key in seen:
            raise ValueError(f"duplicate run_id within trial: {key}")
        seen.add(key)
        groups[row["trial_id"]].append(row)
    repeated = []
    for trial_id, group in groups.items():
        if len({(row["session_id"], row["y_true"]) for row in group}) != 1:
            raise ValueError(f"repeat truth/session mismatch for {trial_id}")
        if len(group) >= 2:
            repeated.append(group)
    probability_equal = class_equal = pair_matches = pair_count = 0
    spans = []
    for group in repeated:
        probabilities = [row["p"] for row in group]
        positive = sum(value >= threshold for value in probabilities)
        negative = len(group) - positive
        probability_equal += len(set(probabilities)) == 1
        class_equal += positive in (0, len(group))
        pair_matches += positive * (positive - 1) // 2 + negative * (negative - 1) // 2
        pair_count += len(group) * (len(group) - 1) // 2
        spans.append(max(probabilities) - min(probabilities))
    return {"n_rows": len(rows), "n_trials": len(groups),
            "repeated_trial_count": len(repeated), "singleton_trial_count": len(groups) - len(repeated),
            "trial_exact_probability_agreement": probability_equal / len(repeated) if repeated else None,
            "trial_class_agreement": class_equal / len(repeated) if repeated else None,
            "pairwise_class_agreement": pair_matches / pair_count if pair_count else None,
            "n_repeat_pairs": pair_count, "max_probability_range": max(spans) if spans else None,
            "mean_probability_range": math.fsum(spans) / len(spans) if spans else None}


def _integer(value: Any, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _confidence(value: float) -> float:
    value = _number(value, "confidence", 0, 1)
    if value in (0, 1):
        raise ValueError("confidence must be strictly between 0 and 1")
    return value


def _threshold(value: float) -> float:
    value = _number(value, "threshold", 0, 1)
    if value in (0, 1):
        raise ValueError("threshold must be strictly between 0 and 1")
    return value


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name} must be a nonempty string without outer whitespace")
    return value


def validate_trials(trials: Iterable[Mapping[str, Any]], *,
                    unique_ids: bool = True) -> list[dict[str, Any]]:
    """Normalize binary observations, rejecting silent joins and malformed data.

    Every row requires trial_id, session_id, y_true and p. The session groups
    dependent observations from the same recording/apparatus session. Distinct
    names do not prove independence. Unknown fields are retained.
    """
    rows = []
    seen: set[str] = set()
    for index, source in enumerate(trials):
        if not isinstance(source, Mapping):
            raise ValueError(f"trial {index} must be a mapping")
        row = dict(source)
        try:
            row["trial_id"] = _identifier(row["trial_id"], "trial_id")
            row["session_id"] = _identifier(row["session_id"], "session_id")
            if not isinstance(row["y_true"], (int, bool)) or row["y_true"] not in (0, 1):
                raise ValueError("y_true must be binary 0 or 1")
            row["y_true"] = int(row["y_true"])
            row["p"] = _number(row["p"], "p", 0, 1)
        except KeyError as error:
            raise ValueError(f"trial {index} missing required field {error.args[0]}") from error
        if unique_ids and row["trial_id"] in seen:
            raise ValueError(f"duplicate trial_id: {row['trial_id']}")
        seen.add(row["trial_id"])
        if "latency_ms" in row and row["latency_ms"] is not None:
            row["latency_ms"] = _number(row["latency_ms"], "latency_ms", 0)
        if "abstain" in row and not isinstance(row["abstain"], bool):
            raise ValueError("abstain must be a boolean")
        rows.append(row)
    if not rows:
        raise ValueError("at least one trial is required")
    return rows


def wilson_interval(successes: int, n: int, confidence: float = 0.95) -> list[float]:
    """Wilson score interval; sampling interpretation requires IID trials."""
    successes = _integer(successes, "successes")
    n = _integer(n, "n", 1)
    confidence = _confidence(confidence)
    if successes > n:
        raise ValueError("successes cannot exceed n")
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    p = successes / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return [max(0.0, centre - radius), min(1.0, centre + radius)]


def binomial_tail(successes: int, n: int, p0: float = 0.5) -> float:
    """Exact (up to floating point) P[X >= successes] under Binomial(n,p0).

    This function calculates a tail, not whether the study permits its use.
    evaluate_trials exposes the test only when iid=True is explicitly passed.
    """
    successes = _integer(successes, "successes")
    n = _integer(n, "n", 1)
    p0 = _number(p0, "p0", 0, 1)
    if successes > n:
        raise ValueError("successes cannot exceed n")
    if successes == 0 or p0 == 1:
        return 1.0
    if p0 == 0:
        return 0.0
    logs = [math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p0) + (n - k) * math.log1p(-p0)
            for k in range(successes, n + 1)]
    maximum = max(logs)
    return min(1.0, math.exp(maximum) * math.fsum(math.exp(x - maximum) for x in logs))


def holm_adjust(p_values: Mapping[str, float]) -> dict[str, float]:
    """Holm family-wise adjustment, preserving original hypothesis names/order."""
    validated = {key: _number(value, f"p_value[{key}]", 0, 1)
                 for key, value in p_values.items()}
    ordered = sorted(validated, key=validated.get)
    result: dict[str, float] = {}
    previous = 0.0
    for index, name in enumerate(ordered):
        previous = max(previous, min(1.0, (len(ordered) - index) * validated[name]))
        result[name] = previous
    return {key: result[key] for key in validated}


def _quantile(values: Sequence[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lo, hi = math.floor(position), math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def _interval(values: Sequence[float], confidence: float) -> list[float] | None:
    if not values:
        return None
    tail = (1 - confidence) / 2
    return [_quantile(values, tail), _quantile(values, 1 - tail)]


def _bootstrap(rows: list[dict[str, Any]], threshold: float, samples: int,
               confidence: float, seed: int) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row["session_id"]].append(row)
    result: dict[str, Any] = {
        "method": "session_cluster_percentile", "samples": samples,
        "seed": seed, "confidence": confidence, "n_clusters": len(groups),
        "accuracy_ci": None, "balanced_accuracy_ci": None, "brier_ci": None,
        "valid_balanced_replicates": 0,
    }
    if len(groups) < 2 or samples == 0:
        return result
    totals = []
    for name in sorted(groups):
        group = groups[name]
        positives = sum(row["y_true"] for row in group)
        tp = sum(row["y_true"] == 1 and row["p"] >= threshold for row in group)
        tn = sum(row["y_true"] == 0 and row["p"] < threshold for row in group)
        brier = math.fsum((row["p"] - row["y_true"]) ** 2 for row in group)
        totals.append((len(group), positives, tp, tn, brier))
    random_state = random.Random(seed)
    accuracies, balanced, briers = [], [], []
    for _ in range(samples):
        draw = [totals[random_state.randrange(len(totals))] for _ in totals]
        n = sum(item[0] for item in draw)
        positive = sum(item[1] for item in draw)
        tp = sum(item[2] for item in draw)
        tn = sum(item[3] for item in draw)
        accuracies.append((tp + tn) / n)
        briers.append(math.fsum(item[4] for item in draw) / n)
        if 0 < positive < n:
            balanced.append((tp / positive + tn / (n - positive)) / 2)
    result.update(accuracy_ci=_interval(accuracies, confidence),
                  balanced_accuracy_ci=_interval(balanced, confidence),
                  brier_ci=_interval(briers, confidence),
                  valid_balanced_replicates=len(balanced))
    return result
