# Shortest Path Blitz — Fastest Solver

[![make.fun bounty](https://make.fun/badge.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Single-source shortest paths on a directed sparse graph with
non-negative integer weights. Reads one case from
`/input/<id>.in`, writes exact integer answers to `/output/<id>.out`.

## Run

```sh
python3 main.py
```

With custom directories (used for local testing):

```sh
MAKEFUN_INPUT_DIR=./input MAKEFUN_OUTPUT_DIR=./output python3 main.py
```

Without an `/input` directory it falls back to stdin → stdout, which
is only a manual-testing convenience — grading uses file I/O.

## How it works

- **C-level parse**: `map(int, data.split())` plus slicing — no
  per-token Python loop.
- **CSR flat arrays** (`off`/`nbr`/`wgt`, built once by counting
  sort). Parallel edges are all kept; the lightest wins by relaxation.
- **Queries grouped per source**, repeated `(s, t)` pairs answered
  once; search stops the moment a source's last target is settled.
- **No O(N) allocation per source**: one `dist` array plus a
  `touched` list for reset — this is what keeps the 291-source and
  458-source tests fast.
- **Two engines, picked per test**:
  - **A — Dijkstra with `heapq` over CSR** for general weights.
  - **B — Dial's circular buckets (no heap)** when `max_w ≤ 2`
    (the many-ties test: weights 0/1/2).
- **Exact integers** throughout — answers can exceed 2^53
  (up to ~10^16); `-1` when unreachable, `0` when `s = t`.
- Special cases without searching: `M = 0`, and all queries `s = t`.

A bidirectional Dijkstra (engine C) was prototyped, fuzzed, and
**dropped**: corrected and list-based it measured only 1.24× vs
engine A on the repeated-pairs synthetic (threshold was 1.5×), and
its first version had a subtle early-stop bug — not worth the risk.
