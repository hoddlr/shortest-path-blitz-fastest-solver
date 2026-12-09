#!/usr/bin/env python3
"""Shortest Path Blitz — fastest solver.

Engines (chosen per test at runtime):
  A: Dijkstra with heapq over a flat CSR adjacency (general weights).
  B: Dial's circular buckets, no heap, when max edge weight <= 2.
Both share: C-level parse, CSR flat arrays, queries grouped per source
with repeated (s, t) pairs answered once, dist handling chosen per test
(fresh [INF]*N per source when sources*N is small, else one dist array
reused across sources with a touched-list reset — no O(N) allocation
per source in the many-source tests), and early stop the moment a
source's last target is settled.
Exact Python integers throughout (answers can exceed 2**53).
"""
import os
import sys
from heapq import heappush, heappop

INF = 1 << 62


def solve_nums(nums):
    n = nums[0]
    m = nums[1]
    q = nums[2]
    ans = [0] * q
    if q == 0:
        return ans
    qbase = 3 + 3 * m
    ss = nums[qbase:qbase + 2 * q:2]
    tt = nums[qbase + 1:qbase + 2 * q:2]
    # All queries s == t: answer 0 without any search.
    if ss == tt:
        return ans
    if m == 0:
        for i in range(q):
            if ss[i] != tt[i]:
                ans[i] = -1
        return ans

    # ---- CSR build (counting sort, once) ----
    us = nums[3:3 + 3 * m:3]
    vs = nums[4:3 + 3 * m:3]
    ws = nums[5:3 + 3 * m:3]
    deg = [0] * n
    for u in us:
        deg[u] += 1
    off = [0] * (n + 1)
    s = 0
    for i in range(n):
        s += deg[i]
        off[i + 1] = s
    nbr = [0] * m
    wgt = [0] * m
    cur = off[:-1]  # writable copy of start positions
    for i in range(m):
        u = us[i]
        p = cur[u]
        cur[u] = p + 1
        nbr[p] = vs[i]
        wgt[p] = ws[i]

    max_w = 0
    for w in ws:
        if w > max_w:
            max_w = w

    # ---- Group queries per source: source -> {target: [answer idx]} ----
    by_src = {}
    for i in range(q):
        s0 = ss[i]
        t0 = tt[i]
        if s0 == t0:
            continue  # ans[i] already 0
        d = by_src.get(s0)
        if d is None:
            by_src[s0] = {t0: [i]}
        else:
            lst = d.get(t0)
            if lst is None:
                d[t0] = [i]
            else:
                lst.append(i)

    dist = [INF] * n
    touched = []
    # Fresh [INF]*N per source is C-fast and drops the touched check from
    # the inner loop; it wins when sources*N is small. With many sources
    # (or a huge N) the touched-reset mode wins instead.
    use_fresh = len(by_src) * n <= 400000

    if max_w <= 2:
        _run_dial(by_src, ans, off, nbr, wgt, dist, touched, max_w, use_fresh, n)
    else:
        _run_heap(by_src, ans, off, nbr, wgt, dist, touched, use_fresh, n)
    return ans


def _run_heap(by_src, ans, off, nbr, wgt, dist, touched, use_fresh, n):
    for src, tmap in by_src.items():
        # Source with no outgoing edge: all its targets unreachable.
        if off[src] == off[src + 1]:
            for idxs in tmap.values():
                for i in idxs:
                    ans[i] = -1
            continue
        remaining = len(tmap)
        if use_fresh:
            dist = [INF] * n
            dist[src] = 0
            heap = [(0, src)]
            push = heappush
            pop = heappop
            while heap:
                d, u = pop(heap)
                if d != dist[u]:
                    continue
                idxs = tmap.pop(u, None)
                if idxs is not None:
                    for i in idxs:
                        ans[i] = d
                    remaining -= 1
                    if remaining == 0:
                        break
                du = d
                for p in range(off[u], off[u + 1]):
                    v = nbr[p]
                    nd = du + wgt[p]
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd, v))
            if remaining:
                for t, idxs in tmap.items():
                    if dist[t] == INF:
                        for i in idxs:
                            ans[i] = -1
            continue
        dist[src] = 0
        touched.append(src)
        heap = [(0, src)]
        push = heappush
        pop = heappop
        while heap:
            d, u = pop(heap)
            if d != dist[u]:
                continue
            idxs = tmap.pop(u, None)
            if idxs is not None:
                for i in idxs:
                    ans[i] = d
                remaining -= 1
                if remaining == 0:
                    break
            du = d
            for p in range(off[u], off[u + 1]):
                v = nbr[p]
                nd = du + wgt[p]
                if nd < dist[v]:
                    if dist[v] == INF:
                        touched.append(v)
                    dist[v] = nd
                    push(heap, (nd, v))
        # Unreached targets stay -1 (ans default 0 -> fix).
        if remaining:
            for t, idxs in tmap.items():
                if dist[t] == INF:
                    for i in idxs:
                        ans[i] = -1
        for v in touched:
            dist[v] = INF
        del touched[:]


def _run_dial(by_src, ans, off, nbr, wgt, dist, touched, max_w, use_fresh, n):
    b = max_w + 1  # bucket count (1..3)
    for src, tmap in by_src.items():
        if off[src] == off[src + 1]:
            for idxs in tmap.values():
                for i in idxs:
                    ans[i] = -1
            continue
        remaining = len(tmap)
        if use_fresh:
            dist = [INF] * n
        dist[src] = 0
        if not use_fresh:
            touched.append(src)
        buckets = [[] for _ in range(b)]
        buckets[0].append(src)
        pending = 1  # queued entries (incl. stale); 0 means all empty
        cur_d = 0
        while remaining and pending:
            idx = cur_d % b
            while not buckets[idx]:
                cur_d += 1
                idx = cur_d % b
            bucket = buckets[idx]
            u = bucket.pop()
            pending -= 1
            d = dist[u]
            if d != cur_d:
                continue  # stale entry
            idxs = tmap.pop(u, None)
            if idxs is not None:
                for i in idxs:
                    ans[i] = d
                remaining -= 1
                if remaining == 0:
                    break
            for p in range(off[u], off[u + 1]):
                v = nbr[p]
                nd = d + wgt[p]
                if nd < dist[v]:
                    if not use_fresh and dist[v] == INF:
                        touched.append(v)
                    dist[v] = nd
                    buckets[nd % b].append(v)
                    pending += 1
        if remaining:
            for t, idxs in tmap.items():
                if dist[t] == INF:
                    for i in idxs:
                        ans[i] = -1
        if not use_fresh:
            for v in touched:
                dist[v] = INF
            del touched[:]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    data = None
    stem = None
    try:
        names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
    except OSError:
        names = []
    if names:
        stem = names[0][:-3]
        with open(os.path.join(in_dir, names[0]), "rb") as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    ans = solve_nums(nums)
    out = "\n".join(map(str, ans)) + "\n"
    if stem is not None:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, stem + ".out"), "w") as f:
            f.write(out)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
