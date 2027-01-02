# R52 — private truth-mapping custody boundary audit

Date: 2027-01-02 UTC  
Status: source-review finding; no deployment or physical experiment.

## Scope

Reviewed the R51 branch at b83591794edc2e501b60388a1a834a6ff573fb4e, including livevision/dataset.py, livevision/__main__.py, tests/test_r11_blind_order.py and scripts/r11_order_audit.py. No owner media, answer keys, production manifests or frozen predictions were opened.

## Confirmed findings

1. **R51's public-manifest change is present.** blind_packet() now places only trial_id and media_ref in each public trial record. The raw per-media SHA-256 and source/session/truth fields remain in the returned private_mapping. This addresses stable raw-hash linkage in the public manifest, subject to the other media side channels already documented in R51.

2. **The custodian boundary is not enforced by the CLI.** The blind-packet CLI accepts an arbitrary --truth-file path and checks only that it is not inside the packet destination. It then writes the mapping as ordinary JSON using write_exclusive_json(). The code does not establish a dedicated custodian-only directory, verify or set Windows ACLs, reject a broadly shared/synchronized location, or prove that the path is inaccessible to the evaluator. Therefore “private mapping” currently means separate path, not a verified access-control boundary. An operator can accidentally place it in a shared parent or synced folder.

3. **The R11 audit script is stale relative to R51.** scripts/r11_order_audit.py still asserts that each public trial row contains sha256 and indexes row["sha256"]. R51's public schema intentionally removes that field. Running this script against the R51 implementation will fail rather than qualify the new design. The unit test tests the new schema, but this standalone audit has not been reconciled.

4. **CLI end-to-end custody is untested by the new R11 unit test.** The unit test calls blind_packet() directly and inspects its returned private_mapping. It does not exercise --truth-file placement, ACLs, packet/truth path collision, or the actual command-line persistence flow.

## Required R53 gate

- Introduce an explicit custodian-root configuration distinct from the evaluator packet root.
- On Windows, verify the effective ACL for the truth root/file and fail closed unless only the designated custodian identity and required system principals can read it; do not silently broaden access.
- Reject truth paths inside the repository, packet tree, evaluator export tree, cloud-synced/shared roots, and any reparse-point escape after canonical resolution.
- Add an end-to-end CLI test proving that the packet contains no source/truth/hash fields and that the truth file is outside the packet and inaccessible under an evaluator identity.
- Reconcile scripts/r11_order_audit.py with the R51 schema; public asset verification must use the private mapping, never a public per-media digest.
- Test backup/export behavior so private mappings cannot enter sanitized public reports.
- Keep mapping custody separate from model execution; the evaluator process must never receive the truth-file path or contents.

Do not deploy R51 or create a new blind packet until these checks pass. A separate path is not a security boundary.

## Operational state

Authorized DESKTOP-PUHG2PP inspection on 2027-01-02: Windows 11 online. Installed HEAD 5864035686e3efb0e8427bd5f100d6d058df0821, branch main, only pre-existing untracked scripts/r49_shuffle_integrity.py. Inbox empty. SQLite read-only PRAGMA quick_check=ok; exactly two jobs, both completed (synthetic_smoke and feature_extract); runtime worker PID 22288, state waiting, active_job null, heartbeat 2027-01-02T01:16:51.434Z. Scheduled tasks LiveVisionLab-worker and LiveVisionLab-dashboard both report Running; last result 267009 is the scheduler's running status, not a failed job. No queue mutation, service restart, pull, migration, package install, active-window interaction, GPU inference or expense.

No new physical sessions, frozen predictions, human observations or chance comparison. IRIS R01's eight holdouts remain spent and unused; RBO July remains unopened. Budget US$300; paid spending US$0.
