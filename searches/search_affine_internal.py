#!/usr/bin/env python3
"""Search for two F4 CISTs with an affine internal-vertex partition.

For a nonzero seven-bit mask m, vertex v is internal in T0 exactly when
parity(v & m) == 0, and internal in T1 otherwise.  The offset-one affine
function only exchanges the names of the two trees, so it need not be tested.

Each candidate is independently checkable from the emitted edge lists; solver
status is discovery evidence only.  UNKNOWN means only that the per-mask time
limit expired, never that the mask is impossible.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from ortools.sat.python import cp_model


NV = 128
DIM = 4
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


def solve_mask(
    mask: int,
    seconds: float,
    workers: int,
    seed: int,
) -> tuple[str, float, int, int, list[list[list[int]]] | None]:
    edges = f4_edges()
    incident: list[list[int]] = [[] for _ in range(NV)]
    for ei, (u, v) in enumerate(edges):
        incident[u].append(ei)
        incident[v].append(ei)

    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{t}_{e}") for e in range(len(edges))] for t in range(2)]
    # p[t][e][0] is edges[e][0] -> edges[e][1]; p[...,1] is the reverse.
    p = [
        [[model.NewBoolVar(f"p_{t}_{e}_{d}") for d in range(2)] for e in range(len(edges))]
        for t in range(2)
    ]
    depth = [
        [model.NewIntVar(0, NV - 1, f"depth_{t}_{v}") for v in range(NV)]
        for t in range(2)
    ]

    for e in range(len(edges)):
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

            color = (v & mask).bit_count() & 1
            is_internal = (t == color)
            degree = sum(x[t][e] for e in incident[v])
            if is_internal:
                model.Add(degree >= 2)
                model.Add(degree <= 3)
            else:
                model.Add(degree == 1)

        for e, (u, v) in enumerate(edges):
            model.Add(depth[t][v] >= depth[t][u] + 1 - NV * (1 - p[t][e][0]))
            model.Add(depth[t][u] >= depth[t][v] + 1 - NV * (1 - p[t][e][1]))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = seed + mask
    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    witness = None
    if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        witness = [
            [list(edges[e]) for e in range(len(edges)) if solver.Value(x[t][e])]
            for t in range(2)
        ]
        assert [len(tree) for tree in witness] == [127, 127]
    return (
        status_name,
        solver.WallTime(),
        solver.NumBranches(),
        solver.NumConflicts(),
        witness,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start-mask", type=int, default=1)
    ap.add_argument("--end-mask", type=int, default=127)
    ap.add_argument("--seconds-per-mask", type=float, default=10.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20260802)
    ap.add_argument("--stop-at-first", action="store_true")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    assert 1 <= args.start_mask <= args.end_mask <= 127

    started = time.time()
    records = []
    hits = []
    for mask in range(args.start_mask, args.end_mask + 1):
        status, wall, branches, conflicts, witness = solve_mask(
            mask, args.seconds_per_mask, args.workers, args.seed
        )
        record = {
            "mask_decimal": mask,
            "mask_binary_bit6_to_bit0": f"{mask:07b}",
            "status": status,
            "wall_seconds": wall,
            "branches": branches,
            "conflicts": conflicts,
        }
        records.append(record)
        print(json.dumps(record), flush=True)
        if witness is not None:
            hit = {
                "affine_rule": "v is internal in T0 iff parity(v & mask) == 0; T1 otherwise",
                "mask_decimal": mask,
                "mask_binary_bit6_to_bit0": f"{mask:07b}",
                "tree_edges_zero_based": witness,
            }
            hits.append(hit)
            if args.stop_at_first:
                break

    payload = {
        "graph": "four-dimensional dual-cube F_4",
        "search_scope": [args.start_mask, args.end_mask],
        "seconds_per_mask": args.seconds_per_mask,
        "workers": args.workers,
        "random_seed_base": args.seed,
        "elapsed_wall_seconds": time.time() - started,
        "status_semantics": "INFEASIBLE is proved for the CP-SAT model; UNKNOWN is only a timeout",
        "records": records,
        "hits": hits,
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"SUMMARY tested={len(records)} hits={len(hits)} output={args.output}", flush=True)


if __name__ == "__main__":
    main()
