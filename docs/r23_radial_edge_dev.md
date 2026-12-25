# R23 — radial lid edge detection failure (2026-12-25 UTC)

Hypothesis: independent edge detection from an approximate stationary hinge can reacquire the far free lid corner after R22 template loss. Exploratory only: reused the spent June laptop07 R21 RGB-only packet, 124 images, no new archive, sensor truth or July group opened. Source: Martín-Martín, Eppner, Brock, RBO Dataset, CC BY 4.0, https://zenodo.org/records/1036660. I viewed crops and selected approximate hinge (412,258), -180 to -60 degree rays, 45–150 px lengths, cross-edge colour contrast, sustained support and endpoint drop, margin gate, two consecutive detections within 15 px. These choices were made with knowledge of R22 development references; no independent blinding. No threshold adjustment after output.

Code frozen c05aa75b98e0b2fed1c06c897dd15c69d11c624c, predictions b4a55ef8d51d9be6cf5a8ac1242ca3691cf9db59 before score. SHA-256 40fd24d18c5800a346f4f97145f218aa32e57336bf1fa47922c10e142b6d19ee; frozen copy matched local text byte-for-byte. An attempted unnecessary score-only selector change caused TypeError before writing a score; restored original indexing at 9ca6ed12aad45f99a5bf39e7c96be46d2b5a0341. Predictor and frozen predictions unchanged. Existing R22 references used without modification.

| Method | Correct within 10 px | Wrong | Abstain |
|---|---:|---:|---:|
| R22 fixed template | 6 | 0 | 5 |
| R23 raw candidate | 0 | 11 | 0 |
| R23 gated edge | 0 | 11 | 0 |
| R23 consecutive consistency | 0 | 11 | 0 |

Edge gate accepted 122/124, consecutive gate 114/124. All 11 sampled predictions wrong even after consecutive gate; median error 63.82 px, range 60.033–67.365 px. 49/124 candidate endpoints within 1 px of the minimum allowed length (45 px). Strong short-ray/interior edge and incorrect identity likely, but cause not isolated: hinge approximate, angle support and endpoint rule not validated. Median margin 15.366555 is not calibrated confidence. Temporal stability cannot certify physical identity, particularly on a wrong static edge. Reject R23; retain R02/R04. Next: test explicit panel contour/endpoint support with known negative cases, no reliance on a single approximate hinge or score margin; qualify on spent development and obtain independent new sessions plus human baseline before confirmatory claims. July holdout untouched.

Owner health and terminal DEVICE_OFFLINE; installed state, SQLite, queue, worker and dashboard unverified. Finite isolated computation on mirbi-linux with existing NumPy/libpng, not registered worker. No packages, deployment, foreground control or paid expense; no new physical session, human comparison, chance baseline, independent instrumented score or H1/H2. No raw media published.
