# Section 5.1 inventory

Source: `add_lesson/Chapters/chapter_5/5.1_coloring-and-upper-bound.pdf` (Lecture 20, West §5.1).
Stored lessons: `def_5_1_coloring` through the Brooks material in `lessons/chapter_05.json`.

Remarks 5.1.17 and 5.1.23, Exercises 20.1–20.11, and the verification appendix are not quiz sources. That includes the join formula χ(G ∨ H) = χ(G) + χ(H), the claim that some ordering makes greedy coloring use exactly χ(G) colors, the smallest-last ordering, the circulant G_{n,k}, and the exercise form of Brooks for (k − 1)-regular critical graphs.

## Definitions

- k-coloring and color class.
- Proper coloring.
- k-colorable, and the chromatic number χ(G).
- k-colorable means the vertices are a union of k independent sets, so k-colorable and k-partite are the same.
- k-chromatic, and optimal coloring.
- k-critical.
- Clique number ω(G).
- Cartesian product.
- Greedy coloring.
- Interval representation, using closed intervals.
- Interval graph.
- ℓ(D), the number of edges in a longest directed path.
- Orientation of a loopless graph.

## Formulas

Each formula also has the Chapter 2–4 definition twin and a numerical compute file. The bipartite orientation with ℓ(D) = 1 is the compute file for Gallai–Roy–Vitaver.

- χ(C5) = χ(Petersen) = 3. Each has an odd cycle and a proper 3-coloring.
- K1 is the only 1-critical graph and K2 is the only 2-critical graph. A parallel edge on K2 keeps χ = 2, so that multigraph is not 2-critical.
- χ ≥ ω and χ ≥ n/α. K4 meets both bounds with the numbers 4, 4, and 1.
- For r ≥ 2 and s ≥ 1, C_{2r+1} ∨ Ks has ω = s + 2 and χ = s + 3. The 5-cycle joined to one vertex has ω = 3 and χ = 4.
- χ(G □ H) equals the larger of χ(G) and χ(H). The product of C5 with K2 has chromatic number 3.
- χ ≤ Δ + 1. A 3-regular loopless graph has χ ≤ 4.
- Welsh–Powell: χ ≤ 1 + max_i min{d_i, i − 1}. On C5 the bound is 3.
- An interval graph has χ = ω, and greedy coloring by left endpoints is optimal. The register intervals a through h have χ = 3 because {b, c, d} is a triangle.
- A k-critical graph has δ ≥ k − 1. A 3-critical graph has δ ≥ 2.
- Szekeres–Wilf: χ ≤ 1 + max δ(H). For the Petersen graph the bound is 4, while χ = 3.
- Gallai–Roy–Vitaver: χ(G) ≤ 1 + ℓ(D), with equality for some orientation. Orienting a bipartite graph from one part to the other gives ℓ(D) = 1.
- Brooks: a connected simple graph that is neither complete nor an odd cycle has χ ≤ Δ. The Petersen graph therefore has χ ≤ 3.

## Concepts

- The breadth-first bipartiteness test, and the odd cycle it finds.
- The 3-critical graphs are the odd cycles, and parallel edges are not critical.
- The odd-cycle join has χ one larger than ω.
- The product coloring g(u) + h(v) modulo k is proper because the difference lies between 1 and k − 1. A difference of k would be 0 modulo k.
- A vertex with d earlier neighbors gets a greedy color at most d + 1.
- Welsh–Powell uses a nonincreasing degree order, and the bound does not exceed Δ + 1.
- The left-endpoint argument uses closed intervals.
- Register allocation: the order a through h uses 3 colors, and one other order uses 4.
- Every k-chromatic graph has a k-critical subgraph.
- Why a k-critical graph has δ ≥ k − 1.
- Szekeres–Wilf may be taken over induced subgraphs, and it improves Δ + 1.
- Gallai–Roy–Vitaver colors by longest paths in a maximal acyclic spanning subdigraph, and the color increases along those arcs.
- An optimal coloring orients edges from the smaller color to the larger one and gives ℓ(D) = χ(G) − 1.
- Reversing breadth-first search puts the root last and gives every other vertex a later neighbor.
- The three cases of Brooks' proof.
- A neighbor inside a leaf block is chosen off that block's cut-vertex.
- For a loopless multigraph, Brooks follows from the underlying simple graph: χ is unchanged and Δ does not fall.
- Brooks implies that the Petersen graph is 3-colorable.

## Identification

Six questions at each difficulty. Keys were recomputed. Greedy coloring reads vertices by increasing x-coordinate, then increasing y-coordinate. The longest-path questions use directed edges and `board.arrows`.

- The vertices of the unique maximum clique, a complete block with a tail.
- The two vertices of the unique maximum independent set outside a clique.
- The vertices of the unique induced odd cycle, a triangle with a tail.
- The vertices of the unique 3-critical subgraph, an odd cycle with a tail.
- The vertices that receive the largest greedy color.
- The edges of the unique longest directed path in a transitive tournament.

## Check

Validation passed with the rest of the bank.

292 question files: 100 definitions, 96 formulas, 72 concept questions, and 24 identification questions. The definition count includes the 48 formula twins. Remarks 5.1.17 and 5.1.23, the exercises, and the verification appendix have no question files.
