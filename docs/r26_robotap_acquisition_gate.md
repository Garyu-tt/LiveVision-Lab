# R26 — RoboTAP archive feasibility and acquisition gate

**Date:** 2026-12-26 UTC  
**Decision:** Do not download the full RoboTAP archive in this run.

## Why this step

R25 selected RoboTAP as a candidate for point identity, visibility and occlusion/reacquisition engineering only. Before acquiring it, measure the exact official archive footprint without downloading or opening benchmark payloads. This is an acquisition decision, not a model experiment.

## Method

Used the official archive URL published by Google DeepMind's TAP repository. A metadata-only HTTP audit read:
- HTTP HEAD response and Content-Length;
- the final ZIP64 locator and ZIP64 end-of-central-directory record;
- the remote ZIP central directory using HTTP byte ranges.

The local reproducibility script is `scripts/r26_robotap_archive_audit.py`. It refuses a changed archive length or a server that ignores byte-range requests. It does not fetch pickle payloads, extract files, unpickle content, or inspect labels.

## Measured archive

- HTTP HEAD: 200.
- Total archive length: **13,558,087,507 bytes** (about 12.63 GiB).
- ZIP64 directory: 7 members, including README and five pickle shards.
- Five pickle shards: **13,558,085,663 compressed bytes** and **38,207,133,004 uncompressed bytes**.
- Metadata transferred: 66,340 bytes across tail and directory requests.
- Payload downloaded: **0 bytes**.

| Shard | Compressed bytes | Uncompressed bytes |
|---|---:|---:|
| split0 | 1,838,970,159 | 6,204,610,710 |
| split1 | 2,344,713,857 | 6,835,282,828 |
| split2 | 2,671,723,426 | 7,971,820,026 |
| split3 | 3,504,417,686 | 8,625,803,948 |
| split4 | 3,198,260,535 | 8,569,614,880 |

The archive is therefore not a small sample package. A single split still requires roughly 1.7–3.3 GB compressed and 6.2–8.6 GB uncompressed. Disk capacity alone is not the reason to defer; the decisive issue is that RoboTAP is an evaluation-only point-tracking benchmark, not instrumented hidden-state truth for LV-P01. Downloading several gigabytes now would not advance the primary physical-session experiment.

## Owner installation audit

Authorized Alsalibi inspection confirmed:
- DESKTOP-PUHG2PP online;
- installed project remains clean at `5864035686e3efb0e8427bd5f100d6d058df0821`;
- `LiveVisionLab-worker` and `LiveVisionLab-dashboard` scheduled tasks both Running;
- read-only SQLite `PRAGMA quick_check=ok`;
- job counts: 0 queued, 0 running, 2 completed, 0 failed, 0 blocked;
- inbox empty; `data/` contains only `iris/`;
- active job null; no service restart, package install, deployment or new queue item.

The existing completed jobs are the IRIS feature extraction replay and synthetic Windows recovery qualification. Neither was repeated.

## Scientific status and decision

- New physical sessions: 0.
- New frozen predictions: 0.
- Human comparison and new chance comparison: not performed.
- July RBO holdout: unopened.
- Eight IRIS holdouts: remain spent; not reused.
- No LV-P01 confirmatory evidence was generated.

RoboTAP remains suitable only for a separately scoped tracker/visibility software qualification. Any later acquisition must first pin the official archive revision and split, review source terms, and select the smallest complete evaluation unit without mixing source videos across splits. Do not treat it as confirmation of hidden physical-state inference.

**Primary next step remains owner-recorded randomized pendulum sessions, independent answer custody, frozen predictions, and blinded human responses.** No public benchmark can replace that design.

## Costs

Paid spending remains **US$0 of US$300**. No external API or paid route used.
