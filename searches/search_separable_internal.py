#!/usr/bin/env python3
"""Search for F4 CISTs whose internal partition is f(A) xor g(B) xor alpha*c.

Here A is bits 0..2, B is bits 3..5, and c is the class bit.  The functions
f and g are arbitrary Boolean functions on three bits.  This is a much larger
but still readily explainable rule class than affine functions on all bits.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ortools.sat.python import cp_model


NV = 128
CLASS_BIT = 6


def f4_edges() -> list[tuple[int, int]]:
    edges: set[tuple[int, int]] = set()
    for u in range(NV):
        cls = (u >> CLASS_BIT) & 1
        local = range(3) if cls == 0 else range(3, 6)
        for bit in (*local, CLASS_BIT):
            edges.add(tuple(sorted((u, u ^ (1 << bit)))))
    out = sorted(edges)
    assert len(out) == 256
    return out


def solve(alpha: int, seconds: float, workers: int, seed: int) -> dict:
    edges = f4_edges()
    incident: list[list[int]] = [[] for _ in range(NV)]
    for ei, (u, v) in enumerate(edges):
        incident[u].append(ei)
        incident[v].append(ei)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{t}_{e}") for e in range(256)] for t in range(2)]
    p = [
        [[model.NewBoolVar(f"p_{t}_{e}_{d}") for d in range(2)] for e in range(256)]
        for t in range(2)
    ]
    depth = [
        [model.NewIntVar(0, NV - 1, f"depth_{t}_{v}") for v in range(NV)]
        for t in range(2)
    ]
    internal1 = [model.NewBoolVar(f"internal1_{v}") for v in range(NV)]
    f = [model.NewBoolVar(f"f_{a}") for a in range(8)]
    g = [model.NewBoolVar(f"g_{b}") for b in range(8)]

    # Gauge freedom: complementing both f and g changes no color.
    model.Add(f[0] == 0)
    for v in range(NV):
        a = v & 7
        b = (v >> 3) & 7
        c = (v >> 6) & 1
        toggle = alpha & c
        allowed = []
        for fv in (0, 1):
            for gv in (0, 1):
                allowed.append((fv, gv, fv ^ gv ^ toggle))
        model.AddAllowedAssignments([f[a], g[b], internal1[v]], allowed)

    for e in range(256):
        model.Add(x[0][e] + x[1][e] <= 1)
        for t in range(2):
            model.Add(p[t][e][0] + p[t][e][1] == x[t][e])

    for t in range(2):
        model.Add(depth[t][0] == 0)
        for v in range(NV):
            incoming = []
            for e in incident[v]:
                u, w = edges[e]
                incoming.append(p[t][e][0] if v == w else p[t][e][1])
            model.Add(sum(incoming) == (0 if v == 0 else 1))
            degree = sum(x[t][e] for e in incident[v])
            # internal1[v]=0: T0 internal and T1 leaf; value 1 reverses this.
            if t == 0:
                model.Add(degree >= 2).OnlyEnforceIf(internal1[v].Not())
                model.Add(degree <= 3).OnlyEnforceIf(internal1[v].Not())
                model.Add(degree == 1).OnlyEnforceIf(internal1[v])
            else:
                model.Add(degree == 1).OnlyEnforceIf(internal1[v].Not())
                model.Add(degree >= 2).OnlyEnforceIf(internal1[v])
                model.Add(degree <= 3).OnlyEnforceIf(internal1[v])
        for e, (u, v) in enumerate(edges):
            model.Add(depth[t][v] >= depth[t][u] + 1 - NV * (1 - p[t][e][0]))
            model.Add(depth[t][u] >= depth[t][v] + 1 - NV * (1 - p[t][e][1]))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = seed + alpha
    status = solver.Solve(model)
    result = {
        "alpha": alpha,
        "status": solver.StatusName(status),
        "wall_seconds": solver.WallTime(),
        "branches": solver.NumBranches(),
        "conflicts": solver.NumConflicts(),
    }
    if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        result.update(
            {
                "f_truth_table_A_0_to_7": [solver.Value(q) for q in f],
                "g_truth_table_B_0_to_7": [solver.Value(q) for q in g],
                "tree_edges_zero_based": [
                    [list(edges[e]) for e in range(256) if solver.Value(x[t][e])]
                    for t in range(2)
                ],
            }
        )
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--alpha", type=int, choices=(0, 1), required=True)
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20260802)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    result = solve(args.alpha, args.seconds, args.workers, args.seed)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "tree_edges_zero_based"}, indent=2))


if __name__ == "__main__":
    main()
