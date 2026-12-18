# Real-Time Search Time-Allocation Benchmark on Unmodified GPLv3 Stockfish

**Published:** December 17, 2026  
**Organization:** Nyingi Enterprises Corp.  
**Data Summary:** [`data/stockfish_root_tm_benchmark_summary.json`](../data/stockfish_root_tm_benchmark_summary.json)

---

## Executive Summary

High-rate autonomous control and real-time search loops must allocate finite compute budgets across easy versus contested decision states under hard clock deadlines without slowing down the inner search loop.

To evaluate a compact root time-allocation controller against a heavily optimized public baseline, Nyingi Enterprises Corp. benchmarked a **C++17** root time-allocation controller (`v1`, extracted cleanly as standalone `root_tm_criticality.patch` against Stockfish `master` `84eda06`, GPL-3.0-or-later) using identical Profile-Guided Optimization (PGO) builds and `fastchess` color-reversed paired games from the standard `UHO_4060_v1` opening book.

Key results for the **logic-equivalent Wave-2 `v1` build** (bit-identical `2,447,458`-node fixed-depth `bench`, zero active evaluation or pruning modifications):

- **Primary Zero-Same-TC-Replay Series (`42,000` games / `21,000` color-reversed game-pairs across `1s–30s`):** **`+1.95 +/- 1.64` Elo** (`LOS = 99.01%`, two-sided `p = 0.0198`, `10,840 W / 20,556 D / 10,604 L`, pentanomial `[115, 4536, 11479, 4738, 132]`).
- **All Wave-2 `v1` Matches Including Same-Opening `4s` and `8s` Replications (`56,000` games / `28,000` game-pairs, unadjusted for opening replay):** **`+1.60 +/- 1.41` Elo** (`LOS = 98.71%`, two-sided `p = 0.0258`, `14,312 W / 27,634 D / 14,054 L`).
- **Game-Clock Forfeits:** `1` candidate time forfeit across `56,000` games (`0.0018%`, occurring once at `8.0+0.08`) vs. `0` baseline forfeits, with zero fixed-depth search-tree perturbation.

---

## Experimental Protocol

- **Baseline:** Unmodified GPLv3 Stockfish `master` (`nn-f12a5c2e781c.nnue`, baseline `bench = 2,447,458` nodes, matching commit `84eda06`), compiled with native `profile-build` (`C++17`, `AVX-512`), `Threads=1`, `Hash=32 MB`.
- **Candidate (`v1` Build & Standalone Patch):** The Wave-2 `v1` binary ran inside a parameterized test harness (with all non-time-management features compiled off and verified bit-identical `bench = 2,447,458` nodes). The standalone GPLv3 `root_tm_criticality.patch` extracts that exact root time-allocation logic cleanly into `Search::Worker::iterative_deepening()` (`src/search.cpp`), trimming time modestly on quiet, stable capture-stage (`capture_stage()`) or decisive positions (`|score| >= 350`), capping single-legal-move time at `min(500 ms, max(1 ms, 0.05 * optimum))` from depth 5, and reallocating up to `+12%` (strictly capped at `tm.maximum()`) toward contested roots where the second-best move gains search effort or triggers a root fail-low.
- **Match Harness & Opening Book Disclosure:** `fastchess` with paired color-reversed games (`-games 2 -repeat`), adjudication `-resign movecount=4 score=700 twosided=true -draw movenumber=40 movecount=8 score=10`. All Wave-2 matches drew sequentially from index `1` of a `10,000`-position `UHO_4060_v1` subset excluding the `5,000`-opening tuning pool (`5,000` distinct starting FENs reused across different time controls; the extra `4s` and `8s` replication matches also replayed openings `1..4000` and `1..3000` at the same time control).
- **Statistical Method:** Exact pentanomial pair-score variance (`LL, LD, DD/WL, WD, WW`) with 95% confidence intervals (`1.96 * SE_Elo`), `z`-scores, Likelihood of Superiority (`LOS`), and two-sided `p`-values. Pooled intervals treat color-reversed game-pairs across time controls (and same-opening replays in the 56,000-game total) as unadjusted independent observations.

---

## Breakdown by Time Control (`v1` Build, Zero Same-TC Opening Replays: 42,000 Games)

| Time Control | Games | Game-Pairs | Score % | Elo (+/- 95% CI) | LOS % | Two-Sided `p` | Candidate Forfeits |
|---|---:|---:|---:|---:|---:|---:|---:|
| `1.0+0.01` (`1s`) | 10,000 | 5,000 | 50.39% | `+2.68 +/- 3.67` | 92.37% | 0.1525 | 0 |
| `2.0+0.02` (`2s`) | 10,000 | 5,000 | 50.66% | `+4.55 +/- 3.44` | 99.52% | 0.0095 | 0 |
| `4.0+0.04` (`4s`) | 10,000 | 5,000 | 50.11% | `+0.76 +/- 3.27` | 67.66% | 0.6469 | 0 |
| `8.0+0.08` (`8s`) | 6,000 | 3,000 | 49.77% | `-1.62 +/- 4.12` | 22.05% | 0.4409 | 1 |
| `15.0+0.15` (`15s`) | 4,000 | 2,000 | 49.75% | `-1.74 +/- 4.83` | 24.06% | 0.4812 | 0 |
| `30.0+0.30` (`30s`) | 2,000 | 1,000 | 51.35% | `+9.38 +/- 6.58` | 99.74% | 0.0052 | 0 |
| **Pooled (`1s–30s`, no same-TC replay)** | **42,000** | **21,000** | **50.28%** | **`+1.95 +/- 1.64`** | **99.01%** | **0.0198** | **1** |

Two additional `v1` same-opening replication runs on the shared book prefix scored `-0.48 +/- 3.65` Elo at `4.0+0.04` (`8,000` games, `0` forfeits) and `+1.91 +/- 4.09` Elo at `8.0+0.08` (`6,000` games, `0` forfeits), bringing the all-Wave-2 `v1` total (`56,000` games, unadjusted for opening replay) to **`+1.60 +/- 1.41` Elo** (`LOS = 98.71%`, `p = 0.0258`).

---

## Standalone Patch Verification on 100%-Disjoint Fishtest Time Controls (63,000 Games, December 18, 2026)

To verify the standalone `root_tm_criticality.patch` directly without any harness code and with **zero opening overlap across all matches**, we applied `root_tm_criticality.patch` via `git apply` onto clean upstream Stockfish `master` (`84eda064146c63fa3b75464ad423d6bffce4d659`), confirmed bit-exact fixed-depth `bench = 2,447,458` nodes, and ran **63,000 games (`31,500` unique contiguous `UHO_4060_v1` openings `1..31500`, `Hash = 64 MB`)** across standard Fishtest STC (`10.0+0.10`), `30.0+0.30`, and LTC (`60.0+0.60`):

| Cohort (Standalone Patch Directly Applied to `84eda06414`) | Disjoint Openings | Games | Paired Openings | Score % | Elo (+/- 95% CI) | LOS % | Two-Sided `p` | SPRT `[0,2]` LLR | Candidate Forfeits |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Pooled Fishtest STC (`10.0+0.10`)** *(3 blocks: `+0.52`, `+1.80`, `+1.17`)* | `1..12000`, `16501..28500` | 48,000 | 24,000 | 50.17% | `+1.17 +/- 1.43` | 94.50% | 0.1100 | `+0.622` | 1 |
| **`30.0+0.30` Mid-TC** | `12001..15000` | 6,000 | 3,000 | 49.91% | `-0.64 +/- 3.79` | 37.08% | 0.7416 | `-0.877` | 0 |
| **Pooled Fishtest LTC (`60.0+0.60`, depth `~24.9`)** *(2 blocks: `+4.63`, `+0.81`)* | `15001..16500`, `28501..31500` | 9,000 | 4,500 | 50.30% | `+2.08 +/- 2.96` | 91.60% | 0.1679 | `+0.949` | 0 |
| **Pooled ALL Standalone Disjoint (`10s / 30s / 60s`)** | **`1..31500` (zero overlap)** | **63,000** | **31,500** | **50.16%** | **`+1.13 +/- 1.22`** | **96.44%** | **0.0713** | **`+0.643`** | **1** |

Every STC block (`3/3`) and every LTC block (`2/2`, zero double-losses and zero forfeits across `9,000` LTC games) scored positively, with consistent `+1.1` to `+2.1` Elo across both short and long controls. Larger official Fishtest SPRT runs remain necessary to push LLR past the `+2.94` pass bound.

---

## Full Disclosure of Separate Experimental Variants Tested (Not in Released Patch)

To avoid selection bias, both other candidate configurations evaluated in the same Wave-2 campaign are reported separately below (neither is included in `root_tm_criticality.patch`):

1. **`v7_joint_eval_pruning_tm` (`20,000` games at `2s` and `4s`):** Warm-started from `v1` and jointly modified evaluation correction tables, four search pruning margins, and `timeman.cpp` horizon (`bench = 2,438,794` nodes vs. `2,447,458` baseline). Scored **`+1.63 +/- 2.40` Elo** (`50.24%`, `LOS = 90.85%`, `p = 0.1829`, `0` forfeits).
2. **`v7_eco_combined_eval_banking` (`36,000` games across `1s–8s`):** Combined variant activating default inner-loop evaluation correction tables and root optimism alongside tighter time cuts (`78%` capture-stage, `82%` decisive) and a shorter late-game horizon (`bench = 2,048,845` nodes vs. `2,447,458` baseline). Scored **`-5.13 +/- 1.84` Elo** overall (`p = 4.17e-8`, `-8.69` at `1s`, `-6.08` at `2s`, `-3.47` at `4s`, `-0.41 +/- 4.20` at `8s`, `0` forfeits); because evaluation and time management changed together, this loss reflects the combined configuration rather than time banking alone.

---

## Scope, Limitations, and Licensing Boundary

1. **Statistical Caveats & Pending Upstream Verification:** Individual time-control wins were strongest at `2s` (`+4.55 +/- 3.44`) and `30s` (`+9.38 +/- 6.58`, `n = 2,000`), whereas `4s`, `8s`, and `15s` were statistically near zero. Because `30s` covers `2,000` games and Wave-2 matches share a `5,000`-position book prefix across time controls, official Stockfish Fishtest STC (`10+0.1`) and LTC (`60+0.6`) SPRT runs on fresh disjoint openings are required to confirm upstream merge eligibility.
2. **Open-Source Attribution & Clean License Separation:** Stockfish is licensed under **GNU GPL-3.0-or-later** (`https://github.com/official-stockfish/Stockfish`). No GPLv3 source code or Stockfish binaries are included in this Apache-2.0 benchmark repository; the standalone C++17 time-allocation patch is maintained separately as a clean GPLv3 fork for community testing.
3. **Commercial & Government Evaluation:** Additional Nyingi non-GPL real-time control and high-assurance verification benchmarks are available to government evaluators and commercial partners under Mutual NDA (`sales@nyingienterprises.com`).
