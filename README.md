# Two completely independent spanning trees in the dual-cube F₄

This repository contains a compact, machine-checkable construction of two
completely independent spanning trees (CISTs) in the four-dimensional
dual-cube `F_4` (128 vertices, 4-regular, 256 edges) — the finite case
recorded as unresolved in [arXiv:2607.25917v1](https://arxiv.org/abs/2607.25917v1),
which proves existence for every dimension `n ≥ 5` and impossibility for
`n ≤ 3`. Together with those results, this case completes the
classification: **the dual-cube `F_n` has two CISTs exactly when `n ≥ 4`.**

The case is tight on edges: two spanning trees of a 128-vertex graph use
254 edges, so only two of `F_4`'s 256 edges are unused.

## The construction

Write a vertex `v` as seven bits `x_0, ..., x_6`. Let

```text
z(v) = x0·x1 ⊕ x2 ⊕ x1·x2 ⊕ x1·x3 ⊕ x3·x4
     ⊕ x1·x5 ⊕ x4·x5 ⊕ x0·x6 ⊕ x3·x6 ⊕ x2·x4·x6.
```

The 64 vertices with `z = 0` are the internal vertices of tree 0 and the 64
with `z = 1` are the internal vertices of tree 1. Each class induces a
connected unicyclic subgraph (64 vertices, 64 edges), and the 128 cut edges
form two connected unicyclic components — so by Araki's CIST-partition
characterization the partition already proves existence. The certificate
also pins the two explicit trees (delete one cycle edge in each induced
subgraph; functionally orient the cut unicycles).

## Verify it yourself (standard library only, no solver)

```bash
python3 certificate/verify_anf_structure.py certificate/anf-construction.json
python3 witness/verify_anf_witness.py witness/results-anf-degree3-10terms.json
```

Both verifiers use Python assertions and therefore refuse to run under
`-O`/`PYTHONOPTIMIZE` (they exit with `FAIL` rather than silently skipping
checks).

The first verifier rebuilds `F_4` from its bit definition, evaluates the
polynomial, reconstructs both trees, and directly checks all 8,128 vertex
pairs for edge-disjoint, internally vertex-disjoint tree paths.

## Simplicity of the rule (bounded negative results)

Within the exact-complement CP-SAT models in `searches/` (each vertex
internal in exactly one tree):

- all 127 nonconstant affine rules on the seven bits are infeasible;
- degree-≤2 ANF is infeasible (degree 3 is the minimum ANF degree in the
  model);
- degree-≤3 ANF with at most nine nonconstant terms is infeasible, so ten
  terms is the minimum term count **among degree-≤3 rules** in the model
  (sparser rules of higher degree were not excluded);
- separable rules `f(x0..x2) ⊕ g(x3..x5) ⊕ α·x6` and eight tested
  relation-based rules are infeasible.

These are exact solver outcomes for the stated finite models — not
solver-independent certificates, and not claims about arbitrary
descriptions or arbitrary pairs of CISTs. See `searches/ENVIRONMENT.md`.

## Layout

- `certificate/` — the compact construction and its solver-free verifier
- `witness/` — an independent fixed-edge witness and its verifier
- `searches/` — CP-SAT search scripts and saved exact outcomes
- `paper/` — LaTeX source of the accompanying note
- `notes/PRIORITY.md` — priority-search status and limits
- `PROVENANCE.md` — how this was produced and what is/isn't established

## License and citation

Documentation, manuscript, and certificate data: **CC BY 4.0** (attribution
required). Code: **MIT**. If you use this construction or its artifacts,
please cite it — see `CITATION.cff`.

## Credits

The CIST-partition characterization used above is due to T. Araki
(*Dirac's condition for completely independent spanning trees*, J. Graph
Theory 77 (2014) 171–179). The dual-cube is due to Li and Peng (ICS 2000).
The classification for `n ≥ 5` and `n ≤ 3` is due to Lalou, Mbarek, Skender,
and Togni (arXiv:2607.25917). See `PROVENANCE.md` for how this repository's
artifacts were produced.
