# R49 — temporal permutation integrity qualification

Date: 2027-01-01 UTC  
Status: synthetic software qualification only; no physical trials or model evaluations.

## Motivation

The R47 temporal-order control requires preserving the exact decoded frame multiset while destroying the original order. Merely shuffling image objects can accidentally carry original PTS, decode indices, or per-frame metadata with them. Re-encoding can introduce codec artifacts. R49 makes the transformation contract explicit and tests its combinatorial integrity.

## Transformation contract

1. Hash each decoded frame's canonical pixel byte representation before permutation.
2. Generate a seeded derangement over frame indices using Fisher–Yates permutation rejection; no index remains in its original slot.
3. Reorder exact decoded frame objects by that permutation. Do not copy source PTS, packet DTS, decode index, filenames, or capture metadata with them.
4. Assign a new monotonic slot timeline at the declared rational frame rate. Preserve the frame multiset exactly; do not re-encode for this integrity step.
5. Keep original input and transformed output as distinct derived artifacts, linked only by a blinded trial UUID. The permutation seed is label-blind and committed before any outcome is available.
6. Treat duplicate pixel frames as separate indexed observations. Index derangement and pixel-multiset preservation are separate assertions; visually identical frames can remain indistinguishable.

## Executed qualification

The script scripts/r49_shuffle_integrity.py --self-test ran on the existing Windows 11 installation using its existing .venv.

- 255 sequence lengths (2 through 256).
- Four deterministic seeds per length.
- 1,020 reproducibility / no-fixed-index / multiset-preservation cases passed.
- Repeated frame hashes were deliberately included.
- Single-frame input was rejected.
- Python bytecode compilation passed.

No packages were installed. No worker job was enqueued because the registered worker has no suitable permutation-integrity job kind; the finite test ran directly in the existing virtual environment. Worker and dashboard were not restarted.

## Important limits

This verifies permutation mechanics only. It does not show that a model uses motion, that the shuffle is perceptually matched, or that the shuffled clip is a valid physical counterfactual. Reassigning monotonic timestamps removes source timestamp leakage but also creates an artificial temporal sequence. Report this as an order-destruction control, not a natural video. A future physical study must compare full ordered video, fixed preregistered frame, and this control on the same new trials, with all variants treated as paired repeated measures clustered by physical session.

The current LV-P01 protocol remains unchanged. No new physical sessions, labels, model predictions, human observations, chance comparison, or confirmatory result were produced. IRIS R01 remains spent and was not accessed.
