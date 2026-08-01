#!/usr/bin/env python3
"""Solver-free verifier for the ten-term ANF F4 construction.

The verifier reconstructs F4 from the source bit definition, evaluates the
Boolean polynomial, checks the induced/cut unicycle certificate, constructs
the two trees by functional orientation, and directly tests every defining
pair of paths.  It uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path


if not __debug__:
    raise SystemExit("FAIL: verifier checks require Python without -O/PYTHONOPTIMIZE")


N = 128
CLASS_BIT = 6


def edge(u: int, v: int) -> tuple[int, int]:
    return (u, v) if u < v else (v, u)


def source_adjacent(u: int, v: int) -> bool:
    if not (0 <= u < v < N):
        return False
    difference = u ^ v
    if difference == 0 or difference & (difference - 1):
        return False
    bit = difference.bit_length() - 1
    if bit == CLASS_BIT:
        return True
    if bit in (0, 1, 2):
        return (u >> CLASS_BIT) == (v >> CLASS_BIT) == 0
    if bit in (3, 4, 5):
        return (u >> CLASS_BIT) == (v >> CLASS_BIT) == 1
    return False


def f4_edges() -> set[tuple[int, int]]:
    return {
        (u, v)
        for u in range(N)
        for v in range(u + 1, N)
        if source_adjacent(u, v)
    }


def anf_value(vertex: int, monomials: list[int]) -> int:
    value = 0
    for monomial in monomials:
        if monomial & vertex == monomial:
            value ^= 1
    return value


def adjacency(
    vertices: set[int], edges: set[tuple[int, int]]
) -> dict[int, set[int]]:
    adj = {v: set() for v in vertices}
    for u, v in edges:
        assert u in vertices and v in vertices
        adj[u].add(v)
        adj[v].add(u)
    return adj


def components(
    vertices: set[int], edges: set[tuple[int, int]]
) -> list[set[int]]:
    adj = adjacency(vertices, edges)
    unseen = set(vertices)
    answer = []
    while unseen:
        root = min(unseen)
        reached = {root}
        queue = collections.deque([root])
        while queue:
            u = queue.popleft()
            for v in sorted(adj[u]):
                if v not in reached:
                    reached.add(v)
                    queue.append(v)
        unseen -= reached
        answer.append(reached)
    return sorted(answer, key=min)


def cycle_edges(order: list[int]) -> set[tuple[int, int]]:
    assert len(order) >= 3 and len(set(order)) == len(order)
    return {
        edge(order[i], order[(i + 1) % len(order)])
        for i in range(len(order))
    }


def cycle_core(
    vertices: set[int], edges: set[tuple[int, int]]
) -> set[int]:
    adj = adjacency(vertices, edges)
    degree = {v: len(adj[v]) for v in vertices}
    remaining = set(vertices)
    queue = collections.deque(sorted(v for v in vertices if degree[v] <= 1))
    while queue:
        u = queue.popleft()
        if u not in remaining:
            continue
        remaining.remove(u)
        for v in adj[u]:
            if v in remaining:
                degree[v] -= 1
                if degree[v] == 1:
                    queue.append(v)
    return remaining


def distances(
    vertices: set[int], edges: set[tuple[int, int]], seeds: set[int]
) -> dict[int, int]:
    adj = adjacency(vertices, edges)
    result = {v: 0 for v in seeds}
    queue = collections.deque(sorted(seeds))
    while queue:
        u = queue.popleft()
        for v in sorted(adj[u]):
            if v not in result:
                result[v] = result[u] + 1
                queue.append(v)
    return result


def orient_unicycle(
    vertices: set[int],
    edges: set[tuple[int, int]],
    directed_cycle: list[int],
) -> dict[int, int]:
    cycle = set(directed_cycle)
    assert len(edges) == len(vertices)
    assert cycle_edges(directed_cycle) <= edges
    assert cycle_core(vertices, edges) == cycle
    outgoing = {
        directed_cycle[i]: directed_cycle[(i + 1) % len(directed_cycle)]
        for i in range(len(directed_cycle))
    }
    adj = adjacency(vertices, edges)
    distance = distances(vertices, edges, cycle)
    assert set(distance) == vertices
    for u in sorted(vertices - cycle):
        parent = [v for v in adj[u] if distance[v] == distance[u] - 1]
        assert len(parent) == 1
        outgoing[u] = parent[0]
    assert set(outgoing) == vertices
    assert {edge(u, v) for u, v in outgoing.items()} == edges
    return outgoing


def tree_audit(
    tree: set[tuple[int, int]], graph: set[tuple[int, int]]
) -> tuple[dict[int, set[int]], list[int], set[int]]:
    assert len(tree) == N - 1 and tree <= graph
    assert len(components(set(range(N)), tree)) == 1
    adj = adjacency(set(range(N)), tree)
    degree = [len(adj[v]) for v in range(N)]
    internal = {v for v in range(N) if degree[v] > 1}
    return adj, degree, internal


def unique_path(adj: dict[int, set[int]], start: int, target: int) -> list[int]:
    parent = {start: None}
    queue = collections.deque([start])
    while queue and target not in parent:
        u = queue.popleft()
        for v in sorted(adj[u]):
            if v not in parent:
                parent[v] = u
                queue.append(v)
    assert target in parent
    answer = [target]
    while answer[-1] != start:
        predecessor = parent[answer[-1]]
        assert predecessor is not None
        answer.append(predecessor)
    return list(reversed(answer))


def direct_pair_audit(
    adj0: dict[int, set[int]], adj1: dict[int, set[int]]
) -> int:
    checks = 0
    for x in range(N):
        for y in range(x + 1, N):
            path0 = unique_path(adj0, x, y)
            path1 = unique_path(adj1, x, y)
            edges0 = {edge(u, v) for u, v in zip(path0, path0[1:])}
            edges1 = {edge(u, v) for u, v in zip(path1, path1[1:])}
            assert edges0.isdisjoint(edges1)
            assert set(path0[1:-1]).isdisjoint(path1[1:-1])
            checks += 1
    assert checks == N * (N - 1) // 2
    return checks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "construction",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("anf-construction.json"),
    )
    args = parser.parse_args()
    raw = args.construction.read_bytes()
    data = json.loads(raw)
    assert data["dimension"] == 4 and data["vertex_count"] == N

    monomials = data["tree1_internal_anf_monomial_masks_decimal"]
    assert isinstance(monomials, list) and monomials
    assert all(isinstance(m, int) and 1 <= m < 128 for m in monomials)
    assert len(monomials) == len(set(monomials)) == 10
    assert max(bin(m).count("1") for m in monomials) == 3

    graph = f4_edges()
    assert len(graph) == 256
    graph_degree = collections.Counter(v for e in graph for v in e)
    assert set(graph_degree) == set(range(N))
    assert set(graph_degree.values()) == {4}

    internal1 = {v for v in range(N) if anf_value(v, monomials)}
    internal0 = set(range(N)) - internal1
    mask = sum(1 << v for v in internal1)
    assert f"{mask:032x}" == data["tree1_internal_mask_hex"]
    assert len(internal0) == len(internal1) == 64

    induced0 = {e for e in graph if set(e) <= internal0}
    induced1 = {e for e in graph if set(e) <= internal1}
    cut = graph - induced0 - induced1
    assert [len(induced0), len(induced1), len(cut)] == [64, 64, 128]

    induced_cycles = data["induced_unique_cycles"]
    omitted = [
        edge(*data["omitted_induced_edges"]["tree0"]),
        edge(*data["omitted_induced_edges"]["tree1"]),
    ]
    for vertices, induced, listed_cycle, removed in (
        (internal0, induced0, induced_cycles["tree0_internal"], omitted[0]),
        (internal1, induced1, induced_cycles["tree1_internal"], omitted[1]),
    ):
        assert len(components(vertices, induced)) == 1
        assert cycle_core(vertices, induced) == set(listed_cycle)
        assert cycle_edges(listed_cycle) <= induced
        assert removed in cycle_edges(listed_cycle)
        assert len(components(vertices, induced - {removed})) == 1

    cut_components = components(set(range(N)), cut)
    directed_cycles = data["directed_cycles_of_cut_graph"]
    assert len(cut_components) == len(directed_cycles) == 2
    cycles_by_component = {}
    for listed in directed_cycles:
        containing = [component for component in cut_components if listed[0] in component]
        assert len(containing) == 1
        component = containing[0]
        assert set(listed) <= component
        assert min(component) not in cycles_by_component
        cycles_by_component[min(component)] = listed

    outgoing: dict[int, int] = {}
    cut_summary = []
    for component in cut_components:
        local_edges = {e for e in cut if e[0] in component}
        listed = cycles_by_component[min(component)]
        local = orient_unicycle(component, local_edges, listed)
        assert set(outgoing).isdisjoint(local)
        outgoing.update(local)
        cut_summary.append(
            {
                "vertices": len(component),
                "edges": len(local_edges),
                "cycle_length": len(listed),
            }
        )
    assert set(outgoing) == set(range(N))

    core0 = induced0 - {omitted[0]}
    core1 = induced1 - {omitted[1]}
    attachments0 = {edge(u, v) for u, v in outgoing.items() if u in internal1}
    attachments1 = {edge(u, v) for u, v in outgoing.items() if u in internal0}
    tree0 = core0 | attachments0
    tree1 = core1 | attachments1
    assert tree0.isdisjoint(tree1)
    assert graph - tree0 - tree1 == set(omitted)

    adj0, degree0, checked_internal0 = tree_audit(tree0, graph)
    adj1, degree1, checked_internal1 = tree_audit(tree1, graph)
    assert checked_internal0 == internal0 and checked_internal1 == internal1
    assert all(degree0[v] == 1 for v in internal1)
    assert all(degree1[v] == 1 for v in internal0)
    pair_checks = direct_pair_audit(adj0, adj1)

    print(
        json.dumps(
            {
                "verdict": "PASS: ten-term cubic-ANF construction gives two CISTs in F4",
                "construction_sha256": hashlib.sha256(raw).hexdigest(),
                "graph_vertices_edges_degree": [N, len(graph), 4],
                "anf_nonconstant_terms_max_degree": [len(monomials), 3],
                "internal_vertex_counts": [len(internal0), len(internal1)],
                "induced_edge_counts": [len(induced0), len(induced1)],
                "cut_components": cut_summary,
                "tree_edge_counts": [len(tree0), len(tree1)],
                "unused_edges": [list(e) for e in sorted(set(omitted))],
                "all_unordered_pair_path_checks": pair_checks,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
