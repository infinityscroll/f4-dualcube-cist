#!/usr/bin/env python3
"""Exact verifier for the fixed ten-term cubic-ANF F4 CIST witness."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path


if not __debug__:
    raise SystemExit("FAIL: verifier checks require Python without -O/PYTHONOPTIMIZE")


NV = 128
CLASS_BIT = 6


def f4_edges() -> set[tuple[int, int]]:
    edges: set[tuple[int, int]] = set()
    for u in range(NV):
        cls = (u >> CLASS_BIT) & 1
        local = range(3) if cls == 0 else range(3, 6)
        for bit in (*local, CLASS_BIT):
            edges.add(tuple(sorted((u, u ^ (1 << bit)))))
    assert len(edges) == 256
    return edges


def adjacency(edges: set[tuple[int, int]]) -> list[list[int]]:
    adj = [[] for _ in range(NV)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    return adj


def check_tree(
    edges: set[tuple[int, int]], valid: set[tuple[int, int]]
) -> tuple[list[list[int]], list[int], set[int]]:
    assert len(edges) == 127
    assert edges <= valid
    adj = adjacency(edges)
    seen = {0}
    queue = collections.deque([0])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    assert len(seen) == NV
    degree = [len(row) for row in adj]
    return adj, degree, {v for v, d in enumerate(degree) if d > 1}


def path(adj: list[list[int]], source: int, target: int) -> list[int]:
    parent = {source: -1}
    queue = collections.deque([source])
    while queue:
        u = queue.popleft()
        if u == target:
            break
        for v in adj[u]:
            if v not in parent:
                parent[v] = u
                queue.append(v)
    assert target in parent
    out = []
    u = target
    while u != -1:
        out.append(u)
        u = parent[u]
    return out[::-1]


def anf_value(v: int, monomials: list[int]) -> int:
    value = 0
    for monomial in monomials:
        if (monomial & v) == monomial:
            value ^= 1
    return value


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("result", type=Path)
    args = ap.parse_args()
    raw = args.result.read_bytes()
    data = json.loads(raw)
    assert data["status"] in ("FEASIBLE", "OPTIMAL")
    monomials = data["anf_monomial_masks_decimal"]
    assert isinstance(monomials, list) and monomials
    assert all(isinstance(m, int) and 1 <= m < 128 for m in monomials)
    assert len(monomials) == len(set(monomials))
    actual_degree = max((bin(m).count("1") for m in monomials), default=0)
    assert data["max_anf_degree"] == actual_degree == 3
    assert len(monomials) == 10
    term_cap = data.get("maximum_nonconstant_terms_constraint")
    assert term_cap is None or len(monomials) <= term_cap
    trees = [
        {tuple(sorted(edge)) for edge in listed}
        for listed in data["tree_edges_zero_based"]
    ]
    valid = f4_edges()
    assert not (trees[0] & trees[1])
    checked = [check_tree(tree, valid) for tree in trees]
    internal = [item[2] for item in checked]
    expected1 = {v for v in range(NV) if anf_value(v, monomials)}
    assert len(expected1) == 64
    assert internal == [set(range(NV)) - expected1, expected1]
    assert not (internal[0] & internal[1])

    pair_checks = 0
    for x in range(NV):
        for y in range(x + 1, NV):
            p0 = path(checked[0][0], x, y)
            p1 = path(checked[1][0], x, y)
            e0 = {tuple(sorted(edge)) for edge in zip(p0, p0[1:])}
            e1 = {tuple(sorted(edge)) for edge in zip(p1, p1[1:])}
            assert not (e0 & e1)
            assert not (set(p0[1:-1]) & set(p1[1:-1]))
            pair_checks += 1
    assert pair_checks == 8128
    unused = valid - trees[0] - trees[1]
    print(
        json.dumps(
            {
                "result_sha256": hashlib.sha256(raw).hexdigest(),
                "maximum_anf_degree": max(bin(m).count("1") for m in monomials),
                "nonconstant_anf_term_count": len(monomials),
                "tree_edge_counts": [len(tree) for tree in trees],
                "internal_vertex_counts": [len(item) for item in internal],
                "unused_edges": [list(edge) for edge in sorted(unused)],
                "all_unordered_pair_path_checks": pair_checks,
                "verdict": "PASS: ten-term cubic-ANF partition and fixed edges define two F4 CISTs",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
