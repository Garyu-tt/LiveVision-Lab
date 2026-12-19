"""Numerical fixtures and design-integrity tests, without optional libraries."""

import math
import unittest

from livevision.statistics import (
    binomial_tail, compare_paired, evaluate_trials, holm_adjust,
    repeat_agreement, validate_trials, wilson_interval,
)


def observation(index, label, p, session=None, **extra):
    return dict(trial_id=str(index), session_id=session or f"session-{index}",
                y_true=label, p=p, **extra)


class StatisticsTests(unittest.TestCase):
    def test_exact_binomial_small_known_distribution(self):
        self.assertAlmostEqual(binomial_tail(8, 10), 56 / 1024, places=14)
        self.assertAlmostEqual(binomial_tail(10, 10), 1 / 1024, places=14)
        self.assertEqual(binomial_tail(0, 10), 1)
        self.assertEqual(binomial_tail(1, 10, 0), 0)
        self.assertEqual(binomial_tail(10, 10, 1), 1)
        self.assertAlmostEqual(binomial_tail(2, 3, 0.2), 0.104, places=14)

    def test_binomial_large_n_does_not_overflow(self):
        self.assertTrue(0 < binomial_tail(600, 1000) < 1e-8)
        self.assertAlmostEqual(binomial_tail(500, 999), 0.5, places=11)

    def test_wilson_standard_example(self):
        low, high = wilson_interval(5, 10)
        self.assertAlmostEqual(low, 0.236593090512564, places=12)
        self.assertAlmostEqual(high, 0.763406909487436, places=12)
        self.assertAlmostEqual(wilson_interval(0, 10)[0], 0, places=14)
        self.assertAlmostEqual(wilson_interval(10, 10)[1], 1, places=14)

    def test_scoring_known_fixture_and_abstention(self):
        rows = [observation(0, 0, 0.1, latency_ms=10),
                observation(1, 1, 0.8, latency_ms=20),
                observation(2, 0, 0.6, latency_ms=30, abstain=True),
                observation(3, 1, 0.4, latency_ms=40)]
        report = evaluate_trials(rows, bins=5, confidence_cutoff=0.75, iid=True,
                                 bootstrap_samples=200)
        self.assertEqual(report["accuracy"], 0.5)
        self.assertEqual(report["balanced_accuracy"], 0.5)
        self.assertAlmostEqual(report["brier_score"], 0.1925)
        self.assertAlmostEqual(report["log_loss"], -sum(map(math.log, [0.9, 0.8, 0.4, 0.4])) / 4)
        self.assertAlmostEqual(report["ece"], 0.375)
        self.assertEqual(report["selective"]["coverage"], 0.5)
        self.assertEqual(report["selective"]["accuracy"], 1)
        self.assertEqual(report["latency_ms"]["p50"], 25)
        self.assertAlmostEqual(report["latency_ms"]["p95"], 38.5)
        self.assertEqual(report["confusion_matrix"], dict(tn=1, fp=1, fn=1, tp=1))

    def test_correlated_frames_do_not_get_iid_significance_by_default(self):
        rows = [observation(i, i % 2, i % 2, session="same-recording") for i in range(100)]
        report = evaluate_trials(rows)
        self.assertIsNone(report["binomial_test"])
        self.assertIsNone(report["wilson_accuracy_ci"])
        self.assertIsNone(report["accuracy_ci"])
        self.assertIsNone(report["cluster_bootstrap"]["accuracy_ci"])
        self.assertEqual(report["n_sessions"], 1)

    def test_cluster_bootstrap_preserves_whole_sessions_and_is_reproducible(self):
        rows = [observation(i, 1, 1, session="all-right") for i in range(20)]
        rows += [observation(i + 20, 1, 0, session="all-wrong") for i in range(20)]
        report = evaluate_trials(rows, bootstrap_samples=500, seed=18)
        self.assertEqual(report["cluster_bootstrap"]["accuracy_ci"], [0, 1])
        self.assertEqual(report, evaluate_trials(list(reversed(rows)), bootstrap_samples=500, seed=18))
        self.assertIsNone(report["balanced_accuracy"])

    def test_imbalanced_majority_classifier_not_mistaken_for_discrimination(self):
        rows = [observation(i, int(i == 9), 0.1) for i in range(10)]
        report = evaluate_trials(rows, bootstrap_samples=0)
        self.assertEqual(report["accuracy"], 0.9)
        self.assertEqual(report["majority_class_accuracy"], 0.9)
        self.assertEqual(report["balanced_accuracy"], 0.5)

    def test_invalid_predictions_and_duplicate_ids_rejected(self):
        for p in (float("nan"), float("inf"), -0.01, 1.01, "0.5", True):
            with self.subTest(p=p), self.assertRaises(ValueError):
                validate_trials([observation(0, 0, p)])
        for label in (-1, 2, 0.5, "1"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                validate_trials([observation(0, label, 0.5)])
        with self.assertRaises(ValueError):
            validate_trials([observation(0, 0, 0.5), observation(0, 0, 0.5)])
        with self.assertRaises(ValueError):
            validate_trials([observation(0, 0, 0.5, abstain="false")])
        with self.assertRaises(ValueError):
            evaluate_trials([])

    def test_mcnemar_known_discordance_and_no_default_pvalue(self):
        model = [observation(i, 1, 1) for i in range(8)]
        human = [observation(i, 1, int(i >= 6)) for i in range(8)]
        result = compare_paired(model, human, iid=True, bootstrap_samples=0)
        self.assertEqual(result["model_only_correct"], 6)
        self.assertEqual(result["human_only_correct"], 0)
        self.assertAlmostEqual(result["mcnemar_exact"]["p_model_greater"], 1 / 64)
        self.assertAlmostEqual(result["mcnemar_exact"]["p_two_sided"], 2 / 64)
        self.assertEqual(result["accuracy_difference_model_minus_human"], 0.75)
        self.assertIsNone(compare_paired(model, human)["mcnemar_exact"])

    def test_pairing_requires_complete_matching_ids_truth_and_sessions(self):
        base = [observation("a", 0, 0.2)]
        for mismatch in ([observation("b", 0, 0.2)],
                         [observation("a", 1, 0.2)],
                         [observation("a", 0, 0.2, session="another")]):
            with self.subTest(mismatch=mismatch), self.assertRaises(ValueError):
                compare_paired(base, mismatch)
        result = compare_paired(base, base, iid=True)
        self.assertEqual(result["mcnemar_exact"]["p_model_greater"], 1)

    def test_holm_step_down_monotonicity_and_names(self):
        result = holm_adjust({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertEqual(list(result), ["a", "b", "c"])
        self.assertAlmostEqual(result["a"], 0.03)
        self.assertAlmostEqual(result["b"], 0.06)
        self.assertAlmostEqual(result["c"], 0.06)
        self.assertEqual(holm_adjust({}), {})

    def test_repeat_probability_and_class_agreement_are_distinct(self):
        rows = [observation("a", 1, 0.8, run_id="one"),
                observation("a", 1, 0.9, run_id="two"),
                observation("b", 0, 0.2, run_id="one"),
                observation("b", 0, 0.7, run_id="two"),
                observation("c", 0, 0.1, run_id="one")]
        result = repeat_agreement(rows)
        self.assertEqual(result["repeated_trial_count"], 2)
        self.assertEqual(result["singleton_trial_count"], 1)
        self.assertEqual(result["trial_exact_probability_agreement"], 0)
        self.assertEqual(result["trial_class_agreement"], 0.5)
        self.assertEqual(result["pairwise_class_agreement"], 0.5)
        with self.assertRaises(ValueError):
            repeat_agreement([rows[0], rows[0]])

    def test_all_abstentions_still_count_in_primary_result(self):
        rows = [observation(0, 1, 0.1, abstain=True), observation(1, 0, 0.9, abstain=True)]
        report = evaluate_trials(rows, bootstrap_samples=0)
        self.assertEqual(report["accuracy"], 0)
        self.assertEqual(report["selective"]["coverage"], 0)
        self.assertIsNone(report["selective"]["accuracy"])


if __name__ == "__main__":
    unittest.main()
