# R18 — frozen RGB motion proxy transfer and temporal negative controls

Date: 2026-12-24 UTC. Exploratory transfer, not independent-session confirmation.

## Protocol
Test the unchanged R17 full-frame motion proxy against the unchanged first-frame edge-density control on two new physical recordings from the same RBO laptop apparatus. Before download or joint-value access, choose the two smallest unused laptop CSV/image archives from the official Zenodo record 1036660 catalog (CC BY 4.0; Martín-Martín, Eppner, Brock, DOI https://doi.org/10.5281/zenodo.1036660). Frozen adapter dc1aa6e; only archive prefix and identity/verification changed. Six-frame nonoverlapping blocks and 50 ms gap threshold unchanged. Publisher-header time alignment retained, no lag fitting. Added predeclared descriptive time-index and all nonzero circular-shift controls (not exchangeable permutations or p-values). No trained model or fitted parameters. Predictions f514cfe pushed before score opened joint CSV; archive access not a security boundary and labels public.

## Source verification
- laptop13_o: 77,465,147 bytes, official MD5 99f456d313136a28867ae1463ad89093, SHA-256 a6e9068da6d2a8c3d6eededc6314c461845466d9cdce58c8ba767ed2bab5e663.
- laptop04_o: 98,896,357 bytes, official MD5 bb16cc3c9d3643fca37085a049d6662b, SHA-256 a5da5621201e066d032cdd3e3cd799767a382ff4c48626959460f87cad6ca372.
Downloaded both through ordinary public API, verified size and MD5, pinned SHA. Raw RGB, depth and CSV remain local. 327 RGB frames, 1096 joint samples, 52/54 supported blocks. First block of each rejected, trailing 3 frames of laptop13 unused.

## Outcome

| Recording | Supported | Motion rho | Static rho | Time-only rho | Shuffled median | Highest nonzero shift rho |
|---|---:|---:|---:|---:|---:|---:|
| laptop13_o | 21/22 | 0.438961 | 0.518182 | 0.303896 | 0.001299 | 0.575325 |
| laptop04_o | 31/32 | 0.643952 | 0.546371 | 0.172984 | 0.002218 | 0.690323 |

Motion beats static in one of two new recordings, and one of three including spent R17. Both new recordings have a nonzero circular shift yielding higher correlation than the contemporaneous proxy. Shift controls are descriptive and have wraparound artifacts; no causal timing conclusion, no multiple-comparison significance or lag selection. Frame blocks are temporally dependent, recordings share apparatus and session independence is unverified. Camera filename/header maximum discrepancies 0.499 and 0.488 ms; camera median bag/header delays 33.884 and 33.712 ms; joint median delays 11.864 and 11.885 ms. These are timestamp differences, not independent synchronization anchors. Retain R02/R04; do not promote R17 proxy. Next: object-specific visual motion with independently defined target and nuisance controls, prefreeze on development, different recordings for transfer; original randomized measured pendulum and human responses still needed.

## Operations
Installed HEAD 5864035 clean, tasks Running, heartbeat 2026-12-24T01:16:13Z, queue 0 pending/0 running/2 completed, inbox empty, data only IRIS, SQLite read-only quick_check ok after initial PowerShell quote error corrected using cmd. Isolated detached R18 worktree; existing environment; finite direct run (no registered RBO worker kind), no service change, no packages, no foreground control, no paid spending. No H1/H2 or human result.
