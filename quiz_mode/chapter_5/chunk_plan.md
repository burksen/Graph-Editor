# Chapter 5 chunk plan

The notes are three lectures, one section each.

- `add_lesson/Chapters/chapter_5/5.1_coloring-and-upper-bound.pdf` is Lecture 20, West §5.1.
- `add_lesson/Chapters/chapter_5/5.2_structure-k-chromatic-graphs.pdf` is Lecture 21, West §5.2.
- `add_lesson/Chapters/chapter_5/5.3_enumerative-coloring.pdf` is Lecture 22, West §5.3.

Stored lessons: `lessons/chapter_05.json`. Question files use lectures 20, 21, and 22.

Chapter 5 has 23 chunks. Section 5.1 is done before 5.2, and 5.2 before 5.3.

| Step | Chunks |
| --- | ---: |
| 1. Inventory | 3 |
| 2. Definitions | 3 |
| 3. Formulas | 3 |
| 4. Concept | 5 |
| 5. Identification | 6 |
| 6. Check | 3 |

1. Inventory for 5.1.
2. Definitions for 5.1: colorings, critical graphs, the clique number, the cartesian product, greedy coloring, interval graphs, and the length of a longest directed path.
3. Formulas for 5.1: the value 3 on C5 and the Petersen graph, small critical graphs, the clique and independence bounds, the odd-cycle join, products, Δ + 1, Welsh–Powell, interval graphs, critical degree, Szekeres–Wilf, Gallai–Roy–Vitaver, and Brooks.
4. Concepts for 5.1 on bipartiteness, critical graphs, products, greedy coloring, and interval graphs.
5. Concepts for 5.1 on critical subgraphs, orientations, and Brooks.
6. Identification, easy and medium, for 5.1.
7. Identification, hard and extreme, for 5.1.
8. Check for 5.1.
9. Inventory for 5.2.
10. Definitions for 5.2: Mycielski's construction, triangle-free graphs, the Grötzsch graph, complete multipartite graphs, the Turán graph, edge-criticality, S-lobes, subdivisions, and branch vertices.
11. Formulas for 5.2. The closed formula for the number of edges of T_{n,r} is not one of them.
12. Concepts for 5.2.
13. Identification, easy and medium, for 5.2.
14. Identification, hard and extreme, for 5.2.
15. Check for 5.2.
16. Inventory for 5.3.
17. Definitions for 5.3: the counting function, the chromatic polynomial, contraction, spanning subgraphs, simplicial elimination, chordal graphs, separators, perfect graphs, and hereditary families.
18. Formulas for 5.3. The polynomial of K6 with one edge subdivided is not one of them.
19. Concepts for 5.3 on counting.
20. Concepts for 5.3 on chordal and perfect graphs. The Perfect Graph Theorem is not one of them.
21. Identification, easy and medium, for 5.3.
22. Identification, hard and extreme, for 5.3.
23. Check for 5.3.

The chapter test and the exam do not get their own files.

## Counts

Formula facts follow the Chapter 2–4 pattern: a definition twin, a symbolic formula, and a numerical compute file, four difficulties each. Identification has six questions at each difficulty in every section, including 5.2. Answer keys were recomputed from the stored graphs.

The bank has 828 question files: 292 in 5.1, 216 in 5.2, and 320 in 5.3.

## Directed paths

Gallai–Roy–Vitaver identification uses the directed-edge fields from `quiz_mode/README.md`. Each edge has `directed: true`, with tail `u` and head `v`, and the question sets `board.arrows`. Greedy-coloring identification reads vertices by increasing x-coordinate, then increasing y-coordinate.

## Left out

Stated or cited results with no proof in these notes have no question files. The inventories list them. In particular: the closed formula for e(T_{n,r}), Remark 21.18's 2n − 3 bound, the Perfect Graph Theorem, König 1916 on splitting the edges of a bipartite graph into Δ matchings, and the exercise that every interval graph is chordal.

The same skips as the approved plan: Remarks 5.1.17 and 5.1.23; Remark 5.2.4, Example 5.2.10, Application 5.2.11, Remark 5.2.21, and Mader 5.2.22–5.2.24; comparability graphs 5.3.23–5.3.25; counting acyclic orientations 5.3.26–5.3.27; every exercise; and the verification appendices.
