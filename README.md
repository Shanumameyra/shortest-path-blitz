# Shortest Path Blitz — Fastest Solver

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/Shanumameyra/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/Shanumameyra/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact, fastest shortest-path solver for the make.fun **Shortest Path Blitz: Fastest Solver Wins** bounty ($2, 3 paid places). Python 3.13, standard library only, no network, no randomness — two runs write byte-identical answers.

## The task

For each query `(s, t)` of one case, write the least total weight of a directed path from `s` to `t`, or `-1` if `t` cannot be reached. Input: `N M Q`, then `M` lines `u v w` (directed edge, `0 ≤ w ≤ 10¹²`, self-loops and parallel edges allowed), then `Q` lines `s t`. Answers are exact integers (they pass 2⁵³ — up to ~10¹⁶), never floats.

## How it is made

`main.py` reads `/input/<id>.in` and writes `/output/<id>.out` (stdin is closed in grading, stdout is ignored):

- **Group queries by source** — one Dijkstra per distinct source instead of one per query (the repeated-pairs test has 50,000 queries over 25 pairs from 6 sources).
- **Early stop** — a source's search ends the moment all of its targets are settled.
- **Two engines, picked per case:**
  - *Heap Dijkstra* (`heapq`, C implementation) — the general engine.
  - *Dial's bucket Dijkstra* — when every edge weight is a small integer (max weight ≤ 16 and the distance span is bounded). Buckets hold bare node ids, so there are no `(distance, node)` tuples and no log factor; on the many-ties test (weights 0, 1, 2) it runs ~1.2–1.5× faster than the heap.
- **Distance-list strategy, picked per case:** a fresh `dist` list per source when sources × N is small (one fast C allocation); a single shared `dist` list with touched-node reset when it is large (the 291-source test runs ~1.2× faster that way).
- **Fast paths:** no edges at all (`M = 0`) answers `0` for `s = t` and `-1` otherwise with no search; a source whose every query asks for itself answers `0` directly.
- **Exactness:** Python ints throughout; zero-weight edges and zero-weight cycles are handled (Dijkstra is correct for non-negative weights, including 0); parallel edges, self-loops, duplicate queries and `s = t` are all covered.

## Run it

```sh
mkdir -p input out
cp <case>.in input/
python3 main.py        # writes out/<case>.out
```

## Verification (local, Python 3.12; grader runs Python 3.13)

- All 4 public examples byte-identical to the kit reference outputs.
- 300 randomized small graphs (zero weights, self-loops, parallel edges, duplicate queries, `s = t`, weights to 10¹²) match Floyd–Warshall exactly — in both distance-list modes.
- 3 runs of the practice case byte-identical (determinism).
- Synthetic worst cases modelled on the hidden-test list (20k-node chain, 21k-node fan-out, 15k-node sparse graph, 50k repeated queries, 0/1/2 ties, 12k-node road grid, 291 sources, mixed graph, no edges) all match a plain reference Dijkstra and run at reference speed or faster on this machine (1 CPU): practice ~0.12 s, chain ~0.12 s, fan-out ~0.17 s, repeated-pairs ~0.24 s, ties ~0.14 s, grid ~0.16 s, many-sources ~0.08 s, mixed ~0.14 s, no-edges ~0.03 s — each far inside its time cap (1.65 s / 1.2 s / 0.6 s on the hidden tests).

## License

MIT — see [LICENSE](LICENSE).
