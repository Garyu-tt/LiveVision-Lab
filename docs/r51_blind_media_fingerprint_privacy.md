# R51 — blind-packet media fingerprint privacy audit

Date: 2027-01-01 UTC  
Status: synthetic regression PASS; candidate isolated on a research branch, not deployed.

## Finding

The public blind-packet manifest currently contains each media file's raw SHA-256. Opaque trial IDs and randomized ordering do not make a media digest opaque: a recipient who can hash candidate source files can perform exact membership/linkage checks. For recordings already present in public datasets, the digest can reveal source identity even when filenames and source paths are removed. If a candidate source is annotated or class-associated, that linkage can undermine blinding. This is a linkability channel, not direct label disclosure in every experiment; exploitability depends on the observer having candidate media or a known digest-to-source mapping.

The metadata-review notice does not cover this cryptographic fingerprint channel.

## Candidate mitigation

- Keep per-media SHA-256 in the private custodian mapping, not the model-facing manifest.
- Keep the packet-manifest SHA-256 as an integrity commitment to the manifest itself; it does not expose each underlying media digest.
- Verify copied media against private hashes before release.
- If public per-file integrity verification is later required, use a separately designed keyed commitment or custodian attestation. Do not publish a stable raw digest by default.

## Isolated qualification

A candidate copy of public livevision/dataset.py was tested in a temporary directory on DESKTOP-PUHG2PP using six synthetic byte fixtures with deterministic reverse ordering. Result: 6/6 copied assets matched private SHA-256; public manifest exposed zero per-media hashes; private truth mapping remained aligned; packet-manifest hash verified. No owner media, IRIS material, production manifest, SQLite row or worker job was used or changed.

The candidate source and regression update are on branch research/r51-private-media-fingerprints. This is not a main-branch merge and not a production deployment. The R11 test is extended to require the public schema to contain only trial_id and media_ref, while private mapping retains the media hash.

## Limits

This does not remove visual clues, embedded metadata, codec/duration/dimension leakage, known-content matching from pixels, operator mapping exposure, or session-level correlation. It is one defense-in-depth change. Hash secrecy is not a substitute for independent physical sessions or an independently held truth key.

## Operational and scientific state

Installed Windows checkout remains unchanged at 5864035686e3efb0e8427bd5f100d6d058df0821; its working tree still has the pre-existing untracked scripts/r49_shuffle_integrity.py. Worker/dashboard remain running, SQLite quick_check is OK, two historical jobs are completed, inbox empty. No pull, migration, service restart, production manifest, new physical session, frozen prediction, human response, GPU inference, paid expense or casino interaction.

IRIS R01's eight holdouts remain spent and unused. RBO July remains unopened. Paid spending US$0 / US$300.
