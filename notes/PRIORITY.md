# Priority status

Summary of the full audit in
`~/codex-fresh-achievement-20260801/f4-priority-audit-root-20260802/PRIORITY-AUDIT.md`
(2026-08-02), plus a same-day addendum resolving its main open risk.

## Bottom line

No earlier public source constructing or proving two CISTs in the
128-vertex dual-cube `F_4` was located in a documented multilingual audit.
Lalou, Mbarek, Skender, and Togni (arXiv:2607.25917v1, submitted 2026-07-28)
publicly identified `F_4` as the first unresolved case and reported more than
700 hours of inconclusive computation. Priority remains provisional pending
expert review; public wording must not claim "first" or "novel."

## Addendum 2026-08-02: the compound-graph risk is now substantially closed

The audit's one unresolved literature risk was Qin, Hao, Chang, *The
Existence of Completely Independent Spanning Trees for Some Compound
Graphs*, IEEE TPDS 31(1) (2020), DOI `10.1109/TPDS.2019.2931904`, which was
paywalled: `F_4` has the compound form `K_{8,8}(Q_3)`, so a sufficiently
general compound-graph theorem could have covered it. Three further
lines of evidence, gathered from accessible primary text, now bound that
risk:

1. **The paper's own abstract** (retrieved in full via Semantic Scholar)
   states a sufficient condition for "a kind of compound graph" and derives
   corollaries only for `L-HSDC_m(m) = Q_m(K_m)`, i.e., compound graphs whose
   clusters are **complete graphs** `K_m`.
2. **The 2023 ACM Computing Surveys** on independent spanning trees (Cheng,
   Wang, Fan, Article 335; Section "Some Compound Graphs", p. 20) describes
   the 2020 result exclusively through the same `L-HSDC` corollaries, and its
   Observation 1 states the general mechanism of this line of work: *n*
   edge-disjoint Hamiltonian cycles in `G` yield *n* CISTs in the compound
   graph of `G` and the **complete graph** `K_{2n}`. `F_4`'s clusters are
   `Q_3`, which is not complete; moreover `Q_3` has 12 edges, fewer than the
   14 required for two edge-disjoint spanning trees on 8 vertices, so any
   hypothesis demanding per-cluster tree pairs fails structurally.
3. **Circumstantial corroboration**: the 2026 preprint's bibliography
   contains the 2020 DOI while its text still declares `F_4` unresolved,
   and its authors include a CIST specialist (Togni). A bibliography entry
   is not a reading of the theorem, so this is circumstantial evidence
   only.

Residual due diligence before any strengthened novelty wording: read the 2020
theorem in full through institutional IEEE access, and complete the audit's
recommended database sweeps (MathSciNet, zbMATH, CNKI, Wanfang) plus
independent expert search.
