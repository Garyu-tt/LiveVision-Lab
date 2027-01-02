# R53 — reconcile the R11 audit with the R51 private-hash schema

Date: 2027-01-02 UTC  
Status: partial engineering gate passed; custody isolation remains blocked.

## Why this step

R52 identified that `scripts/r11_order_audit.py` still expected a public per-media `sha256`, although R51 deliberately moved that digest into the private mapping. The audit therefore tested the obsolete schema and could not qualify the R51 candidate.

## Change

The R11 audit now requires each public row to contain exactly `trial_id` and `media_ref`. It obtains the expected media digest from the private mapping and verifies the copied asset against that private digest and the source fixture. It does not reintroduce a public per-media hash.

## Executed on DESKTOP-PUHG2PP

The R51 candidate `livevision/dataset.py`, corrected audit script and existing R11 unit test were staged under `%TEMP%\\lv-r53-audit`, outside the installed project. The installed package, SQLite, scheduled tasks and untracked R49 file were not modified.

- Corrected R11 standalone audit: 100 synthetic packets × 20 trials; all asset-to-private-hash assertions passed.
- Fixed order predictor: 1,022 / 2,000 correct positions (51.1%).
- Unique private truth orders: 100 / 100.
- Per-packet correct positions ranged from 4 to 16.
- R11 unit test: 1/1 passed.
- An initial unittest module-name invocation failed because unittest was given a filesystem path as a module name; rerunning the test file directly succeeded. Preserve this harness failure in the record.

The 51.1% synthetic result is consistent with the expected approximately chance-level behavior of a fixed class-block predictor after randomized packet order. It is an engineering fixture only, not a model score, inferential test, or physical result.

## Still blocked

R53 does **not** establish Windows custodian isolation. The CLI still accepts an arbitrary truth-file path and does not verify effective ACLs, evaluator identity access, shared/synchronized roots or reparse-point escapes. No separate evaluator account test has been performed. The R51 branch must not be deployed and no blind packet should be generated until that custody gate is implemented and independently tested.

## Operational state

At the start of this cycle, authorized Alsalibi health reported DESKTOP-PUHG2PP online (Windows 11). Installed HEAD remained `5864035686e3efb0e8427bd5f100d6d058df0821`; working tree contained only the pre-existing untracked `scripts/r49_shuffle_integrity.py`. SQLite read-only `PRAGMA quick_check` returned `ok`; exactly two jobs were completed; runtime PID 22288 was waiting with no active job; inbox was empty; both scheduled tasks reported Running. A fresh `git fetch origin main` updated only the remote-tracking ref to `accdee19246ee9d6e0bb2f5a868310f8d9d40319`. No pull, project deployment mutation, queue write, service restart, package install, active-window interaction or GPU inference occurred.

No physical sessions, frozen predictions, human observations, chance comparison or confirmatory result were added. IRIS R01's eight holdouts remain spent and unused; RBO July remains unopened. Paid spending remains US$0 / US$300.
