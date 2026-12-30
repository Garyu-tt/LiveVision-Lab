# R43 — time-reversal control is not a valid primary negative control for LV-P01

Date: 2026-12-30 UTC

## Trigger and literature

Reviewed the psychophysics-grounded *Which Way Does Time Flow?* / AoT-PsyPhyBENCH publication (LREC-COLING 2026). It reports that VLMs often approach chance on forward-versus-backward video judgments, while humans perform better on physically irreversible processes such as free fall and diffusion. The task is specifically informative when the underlying process has an arrow of time.

Public source: https://aclanthology.org/2026.lrec-1.742/

## Physical-model check

LV-P01 observes a pendulum. For an ideal conservative pendulum,

  theta''(t) + (g/L) sin(theta(t)) = 0

is invariant under time reversal theta_r(t) = theta(-t). A reversed ideal trajectory is still a valid solution. Therefore, a model that correctly treats a reversed ideal pendulum as physically possible should not be penalized as though it had failed temporal understanding.

A real pendulum has dissipation. A simple damped model,

  theta''(t) + 2 beta theta'(t) + (g/L) sin(theta(t)) = 0,

is not invariant under time reversal for beta > 0: reversing the clip turns decay into apparent amplitude growth (anti-damping). But this cue depends on measurable damping, clip duration, amplitude, camera noise, and the visibility of the envelope. It cannot be assumed to be equally strong across trials or sessions.

## Decision

1. Keep R40 ordered, final-frame-only, and shuffled-frame conditions as paired diagnostics. Their derivatives remain one source trial and one session cluster.
2. Do not add reverse-playback as a primary negative control, exclusion criterion, endpoint, or confirmatory contrast in the frozen/draft LV-P01 protocol.
3. If reverse playback is ever explored on a separate development set, first estimate damping from independently measured physical traces, freeze the expected envelope effect and clip interval, and report it as a dissipative-arrow-of-time diagnostic—not a generic test of physical understanding.
4. Never infer that reverse playback is invalid merely because it looks unusual. In the ideal conservative limit it is physically valid.
5. Do not apply any new control to the spent IRIS R01 holdouts or open the RBO July holdout.

## Why this matters

A generic reversal control would confound temporal-order sensitivity with knowledge of dissipation. On an almost conservative pendulum, it could label a physically valid trajectory as impossible; on a visibly damped pendulum, the task could collapse into detecting amplitude-envelope direction. Neither outcome cleanly measures the hidden-length inference target.

This is a conceptual model audit only. No video, labels, holdout, prediction, human response, or physical recording was accessed. No protocol hash, sample count, model, prompt, threshold, endpoint, or frozen prediction was changed.

## Host checkpoint

Authorized Alsalibi checks on 2026-12-30: DESKTOP-PUHG2PP online. Existing checkout clean at 5864035686e3efb0e8427bd5f100d6d058df0821, 172 commits behind origin/main, zero ahead. SQLite read-only PRAGMA quick_check=ok; tables include jobs/checkpoints/events/hypotheses/datasets/runtime/reports/ledger; jobs completed=2 only; runtime worker_state=waiting, active_job=null, PID 22288, heartbeat 2026-12-30T07:16:32.302Z; inbox empty; scheduled tasks LiveVisionLab-worker and LiveVisionLab-dashboard both Running. No GPU inference, queue mutation, service restart, install, deployment update, active-window interaction, or paid expense.

A first terminal command used PowerShell syntax against the cmd-oriented remote terminal and failed. A cmd-compatible read-only command then succeeded. No state was changed.

## Scientific status

No new physical sessions, frozen predictions, human observations, chance comparison, or confirmatory result. IRIS R01's eight holdouts remain spent and unused; RBO July holdout remains unopened. LV-P01 remains a draft pending new independently randomized physical sessions and separate ground-truth custody. Paid spend US$0 / US$300.
