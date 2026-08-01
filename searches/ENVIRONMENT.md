# Search environment and status semantics

All files named `results-*.json` record CP-SAT outcomes for the finite
models implemented by the `search_*.py` scripts in this directory. A status
of `INFEASIBLE` is the solver's exact verdict for the stated model;
`FEASIBLE`/`OPTIMAL` emits a witness that must be (and was) checked by the
independent verifiers; `UNKNOWN` means only that a time limit expired.

**These statuses are solver outcomes, not solver-independent
unsatisfiability certificates.** CP-SAT does not emit checkable proofs of
infeasibility, so the negative results carry the usual trust assumptions of
the solver. The positive result does not depend on any of this: it is
established solely by the fixed certificate and the solver-free verifiers.

- `results-anf-degree2.json` was produced on 2026-08-02 with OR-Tools
  9.10.4067 (CP-SAT), CPython 3.x, macOS 26.1, 14 workers,
  `--max-degree 2 --seconds 43200`; the solver returned `INFEASIBLE` after
  1437 s. Together with `results-anf-degree1.json`, this makes degree 3 the
  minimum ANF degree within the exact-complement model.
- The remaining result files were produced 2026-08-02 in the original
  sandboxed environment recorded in the archival working directory.

Model caveat (applies to every negative result here): the model requires
every vertex to be internal in exactly one tree, with 64 internal vertices
per tree. No vertex can be internal in both trees of any CIST pair
(Hasunuma), but a general CIST pair may contain vertices that are leaves in
both trees; such pairs are outside these models.
