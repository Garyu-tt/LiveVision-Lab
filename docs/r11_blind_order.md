# R11 — blind packet source-order leakage (2026-12-22 UTC)

Hypothesis (engineering): replacing names with opaque UUIDs alone does not conceal class or session order if the source manifest is ordered. Randomizing the selected trial list before copying should remove this deterministic order channel, without changing bytes or the source-ID/truth mapping.

The existing installed implementation and main at a62833cc selected a split in manifest order and copied it in that order. This is a potential confound, not evidence that IRIS-P01 used this shortcut. Existing physical protocol requires independent presentation order. The new regression is deliberately constructed: 20 synthetic fixture files, 10 class 0 followed by 10 class 1; one session; no image inference. A fixed prediction string, ten zeros then ten ones, is used for every packet. 100 packets per implementation; no selection on outcome.

| Implementation | Correct / 2000 order predictions | Accuracy | Distinct label orders / 100 |
| --- | ---: | ---: | ---: |
| Original | 2000 | 100% | 1 |
| SystemRandom shuffle before copy | 998 | 49.9% | 100 |

Results retain all 100 realized truth sequences per variant and the fixed prediction. Before digest e392b9b9268a1cbbfb7ea2dbe31766d961e2bdf1aee3bba30243047f4402dfb9; after cb61492f3a0f1b02f9d51a30119305b9a1151c5ab7f88412ac5c35b11d66b437. The generator and ground truth are visible to the test process; this is not independently blinded and neither 2000 placements nor 100 packets are physical trials. Under uniformly shuffled balanced labels the fixed positional rule has expected accuracy 0.5. Exact output varies on repeat because production randomization uses OS randomness.

Patch fcc2fa7: shuffle the selected list using secrets.SystemRandom before copying, not after, so source ordering is not preserved by file creation order. Keep packet manifest and private mapping aligned by opaque ID. No change to source files, scoring, prior commitments or packet schema. The deterministic mock-based regression verifies shuffle invocation and mapping/hash consistency; the two existing blind-packet/committed-scoring tests also pass, 3/3 targeted Windows tests. All 4,000 copied fixture files were hash-verified in the two runs. Run from repository root with `python -m scripts.r11_order_audit before_or_after.json` (exclusive new output file); use the original code revision for before. Full suite not rerun.

Limitations: randomization does not remove labels embedded in pixels, audio, metadata, source-identifying hashes, duration, or known public material. Public hashes can be joined to a known source; source ownership, independently randomized collection, private mapping isolation, and metadata/clue review remain mandatory. Do not treat already disclosed IRIS clips as new holdouts. No H1/H2 or human result.

## Acquisition and operations

New candidate: Prokop & Gelens, iScience 2024, DOI 10.1016/j.isci.2024.109316; replication dataset https://doi.org/10.48804/SB7TNU (CC BY-NC 4.0, source data catalog). Authors report a 0.43 m physical pendulum and video-derived displacement. Public catalog lists all_boxes.dat; RDR metadata API returned a central login HTML page rather than JSON, and the author GitLab raw-file host did not resolve on Windows. No source acquired, no login bypass, no execution/deserialization of external files. Could qualify a length-from-derived-trajectory engineering check if an authorized, safely parsed file becomes available; not raw-video transfer, not randomized hidden labels or human baseline. MSU alternative public record https://doi.org/10.17632/z4hvxjgtbz.2 found but appears to refer to same data, not a new independent physical session; no new archive acquired. Source data not redistributed.

Owner installed HEAD 5864035 clean; both tasks Running, two completed jobs, no queued/running/failed/blocked, inbox empty, data only IRIS, read-only SQLite quick_check ok after correcting shell quoting. Tests executed in separate R11 directory with existing Python; no package install, service restart, paid spending, active-window interaction or new worker job (not a registered job kind). Main patched, installation intentionally unchanged; before generating new confirmatory packets use patched code from isolated current checkout or review deployment separately. Do not regenerate historical frozen packets.

Next: actual original randomized physical collection and human comparison remain necessary. Before any new scoring, verify source provenance, packet randomization, independently held ground truth, metadata review and exact commitment. Retain R04 tracker; R11 changes only packet presentation.
