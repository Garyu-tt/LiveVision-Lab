# R50 — blind packet ordering leakage audit

Date: 2027-01-01 UTC  
Status: confirmed local implementation defect on a synthetic fixture; public main already contains a mitigation.

## Finding

The installed Windows checkout is at `5864035686e3efb0e8427bd5f100d6d058df0821`. Its `livevision/dataset.py::blind_packet` selects rows with a list comprehension and immediately emits public manifest entries in that same order. Opaque random filenames do not randomize manifest order. If an operator supplies rows sorted by class, session, capture time, or another label-correlated field, the order of opaque media references can preserve that information.

## Reproduction

A read-only synthetic test imported the installed module and generated six disposable byte fixtures with labels `[0,0,0,1,1,1]`, all in the same split and with distinct trial/session/parent IDs. Calling the installed `blind_packet` produced private mapping label order `[0,0,0,1,1,1]`; the class-correlated input ordering was preserved in the private mapping. This demonstrates that source order is not randomized; it does not by itself disclose y_true to a model that cannot see the private mapping or otherwise know the relationship between row position and class. Exploitability depends on additional knowledge or correlated side information. No owner media, IRIS material, answer key, production manifest, or database row was read or modified by this test.

## Upstream mitigation

The current public `main` version adds `secrets` and calls `secrets.SystemRandom().shuffle(selected)` before copying assets and emitting public entries. This breaks deterministic preservation of source-row order. The mitigation is present upstream but absent from the installed Windows checkout because it is among the changes not yet deployed.

This is a meaningful improvement, not a complete guarantee of blinding: class-correlated media content, timestamps inside the file, duration, codec, dimensions, filenames embedded in metadata, session grouping, and operator-side mapping can still leak information. The packet builder's own notice correctly requires metadata review. Future audit should test all observable packet-level side channels and ensure the private mapping is stored separately from model-accessible material.

## Operational state

- Public main: `e9f3507f4bea8dc1cbf1b0257f049d5a0597050d` at audit start.
- Installed Windows HEAD: `5864035686e3efb0e8427bd5f100d6d058df0821`.
- GitHub compare: public main is 200 commits ahead; installed checkout is zero commits ahead.
- Compare lists 300 changed files, but only three tracked paths differ at the final tree level: `CONTINUITY.md`, `DATA_LICENSES.md`, and `livevision/dataset.py`. The latter has a four-line net addition (the ordering mitigation); the large commit count is largely accumulated evidence/history, not 200 independent runtime rewrites.
- Local working tree has one untracked `scripts/r49_shuffle_integrity.py`; it was not overwritten or removed.
- SQLite `PRAGMA quick_check=ok`; tables include jobs, checkpoints, events, hypotheses, datasets, runtime, reports and ledger. Exactly two jobs exist and both are completed: synthetic recovery smoke and the spent IRIS feature-only replay. No job was enqueued.
- `state/inbox` is empty. Worker PID 22288 reports waiting with no active job; worker and dashboard scheduled tasks are Running.
- No service restart, migration, pull, package installation, production dataset change, frozen prediction, GPU inference or paid expense.

## Decision

Do not generate blind packets from the installed Windows version until it receives the reviewed upstream mitigation or an independently verified equivalent. Do not fast-forward the 200-commit gap blindly. First prepare a narrow compatibility review and safe deployment/rollback plan; the currently running services and SQLite remain untouched. Re-run the synthetic class-sorted fixture against the reviewed candidate before enabling packet generation.

No new physical sessions, model predictions, human observations, chance comparison or confirmatory result were produced. IRIS R01's eight holdouts remain spent and unused; RBO July remains unopened. Paid spending remains US$0 of US$300.
