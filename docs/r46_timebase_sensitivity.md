# R46 — analytical timing sensitivity of the frozen LV-P01 estimator

Date: 2026-12-31 UTC  
Status: analytic design audit; no physical recording or camera calibration.

## Question

How much uniform media-time scale error would be required, in the ideal small-angle model, to move the nominal 20 cm or 40 cm pendulum frequency across the existing 30 cm class boundary used by the frozen R02 trajectory estimator?

This is a sensitivity calculation for prioritizing metrology. It is not a camera pass criterion and does not change the LV-P01 protocol.

## Frozen estimator inputs

The published R02 estimator uses:
- gravity 9.81 m/s²;
- length boundary 0.30 m;
- frequency grid 0.6–1.6 Hz with 201 points (0.005 Hz spacing);
- six-second primary analysis window in the physical protocol;
- sinusoid fitting against actual sample timestamps.

For an ideal small-angle undamped pendulum:

`T=2π√(L/g)`, `f=1/T`.

If the independent reference time is related to media time by `t_ref = a + b t_media`, a sinusoid at physical frequency `f_ref` appears at `f_media = b f_ref`. The scale factor at which a class crosses the boundary is `b_boundary=f_boundary/f_class`.

## Reproducible result

The standard-library-only script `scripts/r46_timebase_sensitivity.py` was run with the existing Windows project Python in a temporary directory. It reports:

| Nominal length | Ideal period | Ideal frequency | Cycles in 6 s | Media-time scale to boundary |
|---:|---:|---:|---:|---:|
| 20 cm | 0.89714 s | 1.11465 Hz | 6.688 | 0.81650 (−18.35%) |
| 30 cm boundary | 1.09877 s | 0.91011 Hz | 5.461 | 1.00000 |
| 40 cm | 1.26875 s | 0.78818 Hz | 4.729 | 1.15470 (+15.47%) |

The nearest class is therefore the 40 cm condition under a positive media-time scale error: approximately +15.47% in this idealized calculation would move its apparent frequency to the 30 cm boundary. The short condition requires approximately −18.35%.

The 0.005 Hz frequency-grid spacing is much finer than the nominal class-to-boundary separation (24.39 grid intervals for 40 cm; 40.91 for 20 cm). This says only that grid quantization is not the dominant *ideal nominal* margin. It does not establish the estimator's actual error distribution.

## Interpretation and metrology decision

1. Do not turn 15.47% into an acceptable camera timing tolerance. That would consume essentially the entire ideal class margin and ignore tracking, damping, amplitude, exposure integration, rolling shutter, and model mismatch.
2. Do not choose an arbitrary fraction of that margin as a PASS threshold. First measure the full estimator's timing sensitivity under independently generated, timestamp-perturbed trajectories and propagate the uncertainty alongside pixel-tracking uncertainty.
3. Preserve separate components: reference frequency uncertainty, optical decoding/phase uncertainty, camera exposure-window uncertainty, affine clock-fit uncertainty, held-out drift residual, row-dependent rolling-shutter offset, and decoded-frame timing anomalies.
4. Only after those components are quantified on development/calibration material should a versioned numeric acceptance criterion be frozen. The held-back end segment remains evaluation-only; do not refit to it.
5. The R45 LED reference design remains viable. A complementary rolling-shutter method uses slanted blinking LED columns to estimate row delay: Huai et al., *Automated rolling shutter calibration with an LED panel*, Optics Letters 48(4), 847–850 (2023), DOI 10.1364/OL.474375. This calibrates line delay under its assumptions; it does not by itself establish the camera's absolute clock or frame-to-frame exposure timestamps. See https://pubmed.ncbi.nlm.nih.gov/36790956/.

## Reproducibility

- Source: `scripts/r46_timebase_sensitivity.py`
- Output: `results/r46_timebase_sensitivity.json`
- Runtime: existing Windows project virtual environment; standard library only.
- No new package, worker job, GPU inference, physical acquisition, frozen prediction, human response, or answer-key access.
- No protocol hash, sample count, endpoint, model, prompt, threshold, or prior frozen prediction changed.
