"""R46 analytic sensitivity of LV-P01's frozen pendulum frequency boundary.

Design-only calculation. It does not estimate camera performance or change thresholds.
Run: python r46_timebase_sensitivity.py
"""
import json
import math

G = 9.81
LENGTHS_M = (0.20, 0.30, 0.40)
FREQUENCY_MIN_HZ = 0.6
FREQUENCY_MAX_HZ = 1.6
FREQUENCY_STEPS = 201
DURATION_S = 6.0


def period(length_m):
    return 2.0 * math.pi * math.sqrt(length_m / G)


def frequency(length_m):
    return 1.0 / period(length_m)


def main():
    boundary = frequency(0.30)
    grid_step = (FREQUENCY_MAX_HZ - FREQUENCY_MIN_HZ) / (FREQUENCY_STEPS - 1)
    rows = []
    for length in LENGTHS_M:
        f = frequency(length)
        # If reference time = a + b * media_time, fitted media-time frequency is f*b.
        b_boundary = boundary / f
        rows.append({
            "length_m": length,
            "ideal_period_s": period(length),
            "ideal_frequency_hz": f,
            "cycles_in_6s": DURATION_S / period(length),
            "boundary_frequency_hz": boundary,
            "media_time_scale_at_boundary": b_boundary,
            "scale_change_percent_to_boundary": (b_boundary - 1.0) * 100.0,
            "grid_bins_to_boundary": abs(f - boundary) / grid_step,
        })
    result = {
        "run": "R46",
        "status": "analytic_design_only",
        "physical_evidence": False,
        "gravity_m_s2": G,
        "length_boundary_m": 0.30,
        "frequency_grid_hz": {
            "min": FREQUENCY_MIN_HZ,
            "max": FREQUENCY_MAX_HZ,
            "steps": FREQUENCY_STEPS,
            "spacing": grid_step,
        },
        "analysis_window_s": DURATION_S,
        "rows": rows,
        "limitations": [
            "Small-angle undamped ideal pendulum only.",
            "Time-scale boundary is not an acceptable camera calibration tolerance.",
            "Does not include tracking error, damping, finite amplitude, exposure integration, rolling shutter, or session effects.",
            "No protocol parameter or pass threshold is changed.",
        ],
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
