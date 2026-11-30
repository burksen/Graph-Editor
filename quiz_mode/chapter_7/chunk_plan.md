# Chapter 7 chunk plan

This branch starts from the Chapter 6 branch. That pull request is not merged, and Chapter 7 uses the same validator.

Sources:

- `add_lesson/Chapters/chapter_7/7.1-edge-coloring.pdf` is Lecture 26, West §7.1.
- `add_lesson/Chapters/chapter_7/7.2-hamiltonian-cycles.pdf` is Lecture 27, West §7.2.

Stored lessons: `lessons/chapter_07.json`.

Eighteen chunks. Section 7.1 is done before 7.2.

1. Inventory for 7.1.
2. Definitions for 7.1, including an overfull subgraph.
3. Formulas through König's theorem.
4. Formulas from the Petersen graph through the overfull proposition.
5. Concepts on line graphs, bounds, and König's theorem.
6. Concepts on the Petersen graph, Vizing's theorem, and overfull subgraphs.
7. Identification, easy and medium, for 7.1.
8. Identification, hard and extreme, for 7.1.
9. Check for 7.1.
10. Inventory for 7.2.
11. Definitions for 7.2.
12. Formulas through Ore's lemma.
13. Formulas from the closure through Chvátal–Erdős.
14. Concepts on necessary conditions, Dirac, and Ore.
15. Concepts on the closure, Chvátal, paths, and Chvátal–Erdős.
16. Identification, easy and medium, for 7.2.
17. Identification, hard and extreme, for 7.2.
18. Check for 7.2.

## Counts

A formula fact is a definition twin, a symbolic formula, and a numerical compute file. Identification is six questions at each difficulty. Edge colors are the `label` field, with an optional `color` used only for display. The bank has 540 question files: 276 in 7.1 and 264 in 7.2.

## Left out

Shannon's bound, the Overfull Conjecture, Conjecture 7.1.14, the 1-factorization Conjecture, and the Andersen–Goldberg bound are not questions. The overfull definition and Proposition 26.15 are included; their proof is in the notes. Also left out: the line-graph characterization 7.1.15–7.1.18, Holyer's NP-completeness citation, toughness and its conjecture, the directed-cycle section, the sufficiency half of “K_{m,n} is Hamiltonian if m = n”, and every count that the notes know only from a computer check. Exercises and the verification appendix are out.
