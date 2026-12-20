# R03 — real-video pixel tracking development pilot

Date: 2026-12-20 UTC. Research hypothesis (engineering, not LV-P01/H1):
a frozen, lightweight color/shape detector can recover the center of the visible
orange pendulum bob from further filmed clips of the same apparatus. The
first clip is development only; clips 2 and 3 are held back from detector
configuration. This is not a hidden-length classification or a human comparison.

## Material and provenance

Morpheus real-world dataset, pinned revision
`3100bb28926231bd7127d0df8d569329675d44c8`, MIT indicated on dataset card:
https://huggingface.co/datasets/physics-from-video/morpheus-real-world/tree/3100bb28926231bd7127d0df8d569329675d44c8/real-world-cropped/holonomic_pendulum

Tragoudaras et al., *Evaluating Newtonian Mechanics in Video Generative Models
with Real Physical Systems*, ICML 2026, https://openreview.net/forum?id=f4xAzcMug6.
Files `video_{1,2,3}_fps30/cropped_video.mp4` under the above directory were
downloaded locally (17,469,966 bytes total); the exact upstream LFS SHA-256
values are verified by the tracker. No original video or image is redistributed.
Published coordinates are derived from the credited footage. No account data.

## Execution

Existing Windows venv, FFmpeg and NumPy/Pillow; no new dependencies. Separate
Git worktree; existing installation, worker, dashboard, SQLite and inbox not
changed. The queue has no registered job type for this tracker; the finite
run was executed directly, not disguised as a worker job.

Viewed only clip 1 before selecting the RGB threshold, ROI, connected component
area/aspect/fill limits. A single valid component is required, otherwise
abstain; no interpolation or smoothing. Native frame timestamps from ffprobe
are validated against decoded frame count. Frames are resized to 320x256.
The detector/config were committed locally as
`1fece885bf024b07054798ef919cd298eb60c0bd` before downloading clips 2 and 3.
No thresholds were changed after the two additional clips.
All predictions including abstentions and their digests are retained in
`results/morpheus_pixel_r03.json`. The two test outputs were written with
exclusive create before visual reference coordinates were inspected/recorded.
The assistant saw coverage summaries but not detector coordinates when
annotating six prespecified frames per test clip from unmarked contact sheets.
The approximate visual references are not independent instrumented truth
or human participant data. The same assistant developed the detector and
annotated the frames, and the 5 px tolerance was recorded before scoring
but after looking at the unmarked images. Thus this comparison is exploratory.

| Clip | Frames | Returned one candidate |
|---|---:|---:|
| 1 (development) | 584 | 583 |
| 2 (held back) | 439 | 438 |
| 3 (held back) | 431 | 430 |
| 2+3 | 870 | 868 (99.77% coverage) |

12/12 sampled approximate centers were within 5 px in 320x256 coordinates;
median distance 0.873 px, maximum 1.406 px. Coverage is not accuracy over
all frames. There are two abstentions on the held-back clips; these are
retained in the frame records.

## Dependence warning and next gate

The held-back clips look very similar; comparing same-index positions on
429 jointly accepted frames gives median separation 2.091 px and 94.17%
within 5 px. This is a warning that their motions and camera conditions
are highly correlated, not proof that they are copies of one recording.
There are no verified separate capture sessions. Treat the entire set as a
single apparatus development group; do not promote it to LV-P01 confirmation
or use frame counts as statistical sample size. Visible pivot and rod violate
the hidden-length design; no measured length labels have been obtained.
No classification, human performance or neural model inference was done.

Next: qualify tracking on a separately acquired setup with independently
measured bob positions, or collect the original LV-P01 development sessions
with a covered rod, measured lengths, randomized classes and independent
annotation. Before any confirmatory run, audit duplicate/near-duplicate
sources and grouping. Existing IRIS and synthetic preflight are not replayed.
No additional paid expense.
