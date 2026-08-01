#!/usr/bin/env python3
"""Search F4 CISTs with a low-degree algebraic-normal-form partition.

The Boolean variable z(v) is one exactly when v is internal in T1 (and then a
leaf in T0).  It is constrained to be a polynomial over F2 in the seven vertex
bits, of requested maximum degree.  The emitted fixed witness remains the proof;
UNKNOWN is only a timeout.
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-degree", type=int, choices=range(1, 8), required=True)
    ap.add_argument("--seconds", type=float, default=3600)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20260802)
    ap.add_argument("--optimize-sparsity", action="store_true")
    ap.add_argument("--max-terms", type=int)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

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
    depth = [[model.NewIntVar(0, 127, f"d_{t}_{v}") for v in range(NV)] for t in range(2)]
    z = [model.NewBoolVar(f"z_{v}") for v in range(NV)]
    monomials = [m for m in range(128) if m.bit_count() <= args.max_degree]
    coefficient = {m: model.NewBoolVar(f"a_{m:07b}") for m in monomials}
    # Complementing z only exchanges tree labels.  Set z(0)=a_empty=0.
    model.Add(coefficient[0] == 0)
    for v in range(NV):
        active = [coefficient[m] for m in monomials if (m & v) == m]
        # XOR(active) = z[v].  AddBoolXOr enforces XOR(literals)=1.
        model.AddBoolXOr([*active, z[v].Not()])
    model.Add(sum(z) == 64)
    nonconstant_coefficients = [coefficient[m] for m in monomials if m]
    if args.max_terms is not None:
        assert args.max_terms >= 1
        model.Add(sum(nonconstant_coefficients) <= args.max_terms)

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
            if t == 0:
                model.Add(degree >= 2).OnlyEnforceIf(z[v].Not())
                model.Add(degree <= 3).OnlyEnforceIf(z[v].Not())
                model.Add(degree == 1).OnlyEnforceIf(z[v])
            else:
                model.Add(degree == 1).OnlyEnforceIf(z[v].Not())
                model.Add(degree >= 2).OnlyEnforceIf(z[v])
                model.Add(degree <= 3).OnlyEnforceIf(z[v])
        for e, (u, v) in enumerate(edges):
            model.Add(depth[t][v] >= depth[t][u] + 1 - NV * (1 - p[t][e][0]))
            model.Add(depth[t][u] >= depth[t][v] + 1 - NV * (1 - p[t][e][1]))
    if args.optimize_sparsity:
        # First favor fewer terms; within that rough scale, penalize high degree.
        model.Minimize(
            sum((100 + m.bit_count()) * coefficient[m] for m in monomials if m)
        )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = args.seconds
    solver.parameters.num_search_workers = args.workers
    solver.parameters.random_seed = args.seed + args.max_degree
    solver.parameters.log_search_progress = True
    status = solver.Solve(model)
    result = {
        "graph": "four-dimensional dual-cube F_4",
        "max_anf_degree": args.max_degree,
        "monomial_variable_count": len(monomials),
        "optimized_sparsity": args.optimize_sparsity,
        "maximum_nonconstant_terms_constraint": args.max_terms,
        "status": solver.StatusName(status),
        "wall_seconds": solver.WallTime(),
        "branches": solver.NumBranches(),
        "conflicts": solver.NumConflicts(),
        "status_semantics": "FEASIBLE/OPTIMAL emits a checkable witness; UNKNOWN is only timeout",
    }
    if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        chosen = [m for m in monomials if solver.Value(coefficient[m])]
        result["anf_monomial_masks_decimal"] = chosen
        result["anf_monomial_bit_sets"] = [
            [bit for bit in range(7) if (m >> bit) & 1] for m in chosen
        ]
        result["tree_edges_zero_based"] = [
            [list(edges[e]) for e in range(256) if solver.Value(x[t][e])]
            for t in range(2)
        ]
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "tree_edges_zero_based"}, indent=2))


if __name__ == "__main__":
    main()
