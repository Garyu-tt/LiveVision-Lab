#!/usr/bin/env python3
"""R31 uncertainty bounds for trifilar pendulum calculations.

No video, labels, or dataset files are read. Relative standard uncertainties
are propagated in log space. RSS is conditional on independent inputs; the
linear sensitivity bound is conservative when covariance is unknown.
"""
import math

VIDEO_MOI_COEFFICIENTS = {
    "mass": 1.0, "gravity": 1.0, "radius": 2.0,
    "length": -1.0, "period": 2.0,
}
ANALYTIC_PERIOD_COEFFICIENTS = {
    "moi": 0.5, "length": 0.5, "mass": -0.5,
    "gravity": -0.5, "radius": -1.0,
}


def _validated(coefficients, relative_std):
    if not coefficients:
        raise ValueError("at least one sensitivity coefficient is required")
    terms = []
    for key, coefficient in coefficients.items():
        if key not in relative_std:
            raise ValueError("missing relative uncertainty: " + key)
        c = float(coefficient)
        u = float(relative_std[key])
        if not math.isfinite(c) or not math.isfinite(u) or u < 0:
            raise ValueError("coefficients must be finite and uncertainties finite/non-negative")
        terms.append((c, u))
    return terms


def independent_rss(coefficients, relative_std):
    """Relative standard uncertainty assuming mutually independent inputs."""
    terms = _validated(coefficients, relative_std)
    return math.sqrt(sum((c * u) ** 2 for c, u in terms))


def conservative_linear_bound(coefficients, relative_std):
    """First-order worst-case relative bound without a covariance assumption."""
    terms = _validated(coefficients, relative_std)
    return sum(abs(c) * u for c, u in terms)


def uncertainty_summary(coefficients, relative_std):
    return {
        "independent_rss_relative_standard_uncertainty": independent_rss(coefficients, relative_std),
        "conservative_linear_relative_bound": conservative_linear_bound(coefficients, relative_std),
        "interpretation": "RSS requires independent inputs; linear bound is used when covariance is unknown.",
    }
