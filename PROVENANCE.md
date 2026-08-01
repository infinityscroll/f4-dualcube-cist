# Provenance and verification

## How this result was produced

The CP-SAT search programs, the certificate, the verifiers, and the initial
drafts of the documentation in this repository were generated with AI tooling
(OpenAI Codex), directed and released by the repository owner. The archival
working directory with the original run logs and hashes is preserved
separately and unmodified.

The mathematical claim does **not** rest on trusting any of that: the
release-facing artifact is a fixed compact certificate
(`certificate/anf-construction.json`) checked by a solver-free,
standard-library-only verifier (`certificate/verify_anf_structure.py`),
which reconstructs the graph from its bit definition, evaluates the
ten-term polynomial, rebuilds both trees, and directly tests all 8,128
vertex pairs for edge-disjoint and internally vertex-disjoint paths.
An independent fixed-edge witness (`witness/`) passes a second verifier,
and the construction was additionally re-verified on 2026-08-02 by a
from-scratch checker written without reference to the code in this
repository.

## What is established and what is not

Established:

- The ten-term cubic ANF rule partitions the 128 vertices into two 64-vertex
  classes that form a CIST partition of `F_4`, and the two explicit trees in
  the certificate are completely independent spanning trees.
- Within the saved exact-complement CP-SAT models: all 127 affine rules,
  degree-1 ANF, and degree-at-most-3 ANF with at most nine nonconstant terms
  are infeasible, as are the tested separable and relation rule classes.

Not established:

- Solver-independent minimality certificates; minimality over arbitrary
  descriptions or arbitrary CIST pairs (the searches require every vertex to
  be internal in exactly one tree).
- Literature priority (see `notes/PRIORITY.md`): no "first"/"novel" claims.
- Peer review, publication, or any external validation.
