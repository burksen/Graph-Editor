# Section 3.3 inventory

Source: `add_lesson/Chapters/chapter_3/3-23-algorithm-factor(1).pdf`, Lecture 16 (West §3.3).
Stored lessons: `def_3_3_factor`, `thm_3_3_tutte`, `prop_3_3_parity`, `def_3_3_join`, `cor_3_3_berge`, `cor_3_3_petersen`, `thm_3_3_twofactor`.

Both optional subsections, including f-factors, are omitted and are not quiz sources. Exercises 16.1–16.10 stay on the PDF.

## Used but not proved as a written argument

- The Petersen graph has 6 perfect matchings, and any two share an edge. The notes verify that by enumeration.
- The Eulerian circuit used to orient a 2k-regular graph is the theorem from section 1.1.

## Definitions

- Factor and k-factor.
- Odd component and o(H).
- A 1-factor is a spanning 1-regular subgraph. Its edges are a perfect matching. A loop contributes 2, so a 1-factor contains no loop. Deleting a perfect matching from a 3-regular graph leaves a 2-factor.
- The join of two simple graphs.
- Tutte's condition: a 1-factor exists exactly when o(G − S) is at most the size of S for every S.

## Formulas

- o(G − S) minus the size of S has the same parity as n(G). If the order is even and there is no 1-factor, some difference is at least 2.
- Twice the matching number equals n(G) minus the maximum of that difference. The path on 5 vertices has matching number 2.
- The 16-vertex 3-regular graph in the notes, a centre joined to three copies of K_4 minus an edge, has no 1-factor. Deleting the centre leaves three components of order 5.
- For every integer k at least 1, every 2k-regular graph has a 2-factor. K_5 is 4-regular, so it has one. A 0-regular graph on at least one vertex has none.
- The Petersen count above. The numerical question asks for 6.

## Identification

- A Tutte vertex: the centre of a star, the only vertex v with o(G − v) greater than 1.
- Vertices in the odd component of G minus a marked vertex. The even components are the attached edges.
- Edges of a 2-factor. The outer cycle is one, and the chords from one vertex are not.
- A cut-edge between two cliques. Petersen's hypothesis forbids a cut-edge.

## Concepts

- A 1-factor and a violating set are the two certificates.
- Loops and extra parallel edges can be deleted without changing the condition or the existence of a 1-factor.
- Adding an edge does not increase the number of odd components.
- When every component outside the universal vertices is complete, the condition builds a 1-factor. Otherwise the proof recombines two 1-factors of graphs with one added edge.
- Every 3-regular graph with no cut-edge has a 1-factor. A loop would force another edge to be a cut-edge. Each odd component has at least three edges leaving it.
- The Eulerian orientation splits into a k-regular bipartite graph, and a 1-factor of that graph is a 2-factor of the original.
- Degree 0 is outside the 2-factor theorem. West's statement without the positive-degree hypothesis is corrected in the notes.
- The K_5 circuit in the notes produces a 2-factor.
- Any two perfect matchings of the Petersen graph share an edge, so it has no two edge-disjoint 1-factors. That claim is the enumeration cited above.

## Check

Validation passed with the rest of the bank.

144 question files: 40 definitions, 40 formulas, 48 concept questions, and 16 identification questions. The enumeration and the section 1.1 Eulerian citation are marked. f-factors and the exercises have no question files.
