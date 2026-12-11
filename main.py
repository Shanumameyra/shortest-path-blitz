#!/usr/bin/env python3
"""Shortest Path Blitz — fastest exact solver (Python 3.13, stdlib only).

Reads one case from /input/<id>.in, writes answers to /output/<id>.out.
For each query (s, t): least total weight of a directed path s -> t, or -1.

Method: group queries by source, run one Dijkstra per distinct source,
stop as soon as every target of that source is settled. Two engines:
  * heap Dijkstra (heapq, C implementation) — the general engine;
  * Dial's bucket Dijkstra — when all edge weights are small integers
    (max_w <= 16 and the distance range stays bounded), buckets of bare
    node ids beat the binary heap (no tuples, no log factor).
Exact Python ints throughout (answers pass 2**53); no floats, no network,
no randomness, no clock — two runs write byte-identical output.
"""

import os
from heapq import heappop, heappush

INF = 1 << 62
DIAL_MAX_W = 16
DIAL_MAX_SPAN = 500_000
# Sources x N above this uses one shared dist list with touched tracking;
# below it, a fresh dist list per source is cheaper. Overridable for tests.
TOUCHED_THRESHOLD = int(os.environ.get("SPB_TOUCHED_THRESHOLD", "200000"))


def _dijkstra_heap(source, remaining, adj, dist, touched):
    """Heap Dijkstra from `source`.

    `remaining` is a set of target nodes; targets are discarded as they are
    settled, and the search stops as soon as it is empty. `dist` is a
    scratch list shared across sources (INF = unsettled); every node whose
    distance is set is appended to `touched` once, so the caller can reset
    exactly those entries afterwards. Unreached targets keep dist INF.
    """
    dist[source] = 0
    touched.append(source)
    heap = [(0, source)]
    push = heappush
    pop = heappop
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if u in remaining:
            remaining.discard(u)
            if not remaining:
                return
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                if dist[v] == INF:
                    touched.append(v)
                dist[v] = nd
                push(heap, (nd, v))


def _dijkstra_dial(source, remaining, adj, dist, touched, done, max_w):
    """Dial's bucket Dijkstra from `source`, for small integer weights.

    Buckets hold bare node ids; the bucket index encodes the distance, so
    no (distance, node) tuples are built. `cur` is the smallest unsettled
    distance; every queued node lies in [cur, cur + max_w], so the next
    non-empty bucket is at most max_w + 1 steps ahead. A popped entry is
    stale when dist[u] != cur (it was relaxed again to a smaller distance)
    or when u is already settled (a duplicate entry at the same distance).
    Same contract as _dijkstra_heap; `done` marks settled nodes.
    """
    mod = max_w + 1
    buckets = [[] for _ in range(mod)]
    dist[source] = 0
    touched.append(source)
    buckets[0].append(source)
    pending = 1
    cur = 0
    while pending and remaining:
        while not buckets[cur % mod]:
            cur += 1
        bucket = buckets[cur % mod]
        while bucket:
            u = bucket.pop()
            pending -= 1
            if dist[u] != cur or done[u]:
                continue
            done[u] = 1
            if u in remaining:
                remaining.discard(u)
                if not remaining:
                    return
            for v, w in adj[u]:
                nd = cur + w
                if nd < dist[v]:
                    if dist[v] == INF:
                        touched.append(v)
                    dist[v] = nd
                    buckets[nd % mod].append(v)
                    pending += 1


def _dijkstra_heap_free(source, remaining, adj, dist):
    """Heap Dijkstra without touched tracking (fresh `dist` per source).

    Same algorithm as _dijkstra_heap, but `dist` is allocated fresh for
    this source, so nothing needs recording for a later reset. Used when
    the number of sources times N is small, where a fresh list (one fast
    C-level allocation) beats tracking and resetting touched nodes.
    """
    dist[source] = 0
    heap = [(0, source)]
    push = heappush
    pop = heappop
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if u in remaining:
            remaining.discard(u)
            if not remaining:
                return
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd, v))


def _dijkstra_dial_free(source, remaining, adj, dist, done, max_w):
    """Dial's bucket Dijkstra without touched tracking (fresh dist/done).

    Same algorithm as _dijkstra_dial; `dist` and `done` are allocated fresh
    for this source, so no reset bookkeeping is needed.
    """
    mod = max_w + 1
    buckets = [[] for _ in range(mod)]
    dist[source] = 0
    buckets[0].append(source)
    pending = 1
    cur = 0
    while pending and remaining:
        while not buckets[cur % mod]:
            cur += 1
        bucket = buckets[cur % mod]
        while bucket:
            u = bucket.pop()
            pending -= 1
            if dist[u] != cur or done[u]:
                continue
            done[u] = 1
            if u in remaining:
                remaining.discard(u)
                if not remaining:
                    return
            for v, w in adj[u]:
                nd = cur + w
                if nd < dist[v]:
                    dist[v] = nd
                    buckets[nd % mod].append(v)
                    pending += 1


def _find_case(in_dir):
    """Return the path of the single .in file in `in_dir`."""
    for name in os.listdir(in_dir):
        if name.endswith(".in"):
            return os.path.join(in_dir, name)
    raise FileNotFoundError("no .in file in " + in_dir)


def solve():
    # The harness mounts the case at /input and the answers at /output in
    # the grader, and names both through the environment (MAKEFUN_INPUT_DIR
    # / MAKEFUN_OUTPUT_DIR): under the process driver those are host temp
    # dirs, not the literal paths. Read the variables first, then the
    # literal mounts, then a local input/ + out/ pair for manual runs.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        in_path = _find_case(in_dir)
    except OSError:
        in_path = _find_case("input")
        out_dir = "out"

    with open(in_path, "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    adj = [[] for _ in range(n)]
    max_w = 0
    idx = 3
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        adj[u].append((v, w))
        if w > max_w:
            max_w = w

    # Group queries by source: one Dijkstra per distinct source.
    by_src = {}
    for qi in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        lst = by_src.get(s)
        if lst is None:
            by_src[s] = [(qi, t)]
        else:
            lst.append((qi, t))

    ans = [0] * q
    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for s, lst in by_src.items():
            for qi, t in lst:
                ans[qi] = 0 if s == t else -1
    else:
        use_dial = max_w <= DIAL_MAX_W and (n - 1) * max_w <= DIAL_MAX_SPAN
        # Fresh dist lists cost O(N) per source (one fast C allocation);
        # touched tracking costs O(reach) per source. Track only when the
        # fresh-list cost (sources x N) dwarfs the reach — the many-sources
        # test (291 sources over ~18k nodes) is where tracking wins.
        use_touched = len(by_src) * n > TOUCHED_THRESHOLD
        if use_touched:
            dist = [INF] * n
            done = bytearray(n)
            touched = []
            for s, lst in by_src.items():
                remaining = set(t for _, t in lst)
                if len(remaining) == 1 and s in remaining:
                    # Every query from this source asks for the source itself.
                    continue  # ans already 0 for all of them
                if use_dial:
                    _dijkstra_dial(s, remaining, adj, dist, touched, done, max_w)
                else:
                    _dijkstra_heap(s, remaining, adj, dist, touched)
                for qi, t in lst:
                    d = dist[t]
                    ans[qi] = -1 if d == INF else d
                for v in touched:
                    dist[v] = INF
                    done[v] = 0
                del touched[:]
        else:
            for s, lst in by_src.items():
                remaining = set(t for _, t in lst)
                if len(remaining) == 1 and s in remaining:
                    continue  # ans already 0 for all of them
                dist = [INF] * n
                if use_dial:
                    _dijkstra_dial_free(s, remaining, adj, dist, bytearray(n), max_w)
                else:
                    _dijkstra_heap_free(s, remaining, adj, dist)
                for qi, t in lst:
                    d = dist[t]
                    ans[qi] = -1 if d == INF else d

    name = os.path.basename(in_path)
    stem = name[:-3] if name.endswith(".in") else name
    text = "\n".join(map(str, ans)) + "\n"
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, stem + ".out"), "w") as f:
            f.write(text)
    except OSError:
        os.makedirs("out", exist_ok=True)
        with open(os.path.join("out", stem + ".out"), "w") as f:
            f.write(text)


if __name__ == "__main__":
    solve()

