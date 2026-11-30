# Section 5.3 inventory

Source: `add_lesson/Chapters/chapter_5/5.3_enumerative-coloring.pdf` (Lecture 22, West §5.3).
Stored lessons continue in `lessons/chapter_05.json`.

Comparability graphs 5.3.23–5.3.25, counting acyclic orientations 5.3.26–5.3.27, Exercises 22.1–22.11, and the verification appendix are not quiz sources.

## Definitions

- χ(G; k), the number of proper colorings with colors 1 through k.
- The falling factorial k_(r), with k_(0) = 1.
- p_r(G), the number of partitions into r nonempty independent sets.
- The chromatic polynomial: degree n(G) and leading coefficient 1.
- Contraction G · e, with parallel edges discarded.
- G⟨S⟩ and its number of components.
- Simplicial vertex.
- Simplicial elimination ordering.
- Chord of a cycle.
- Chordless cycle, and chordal graph.
- x,y-separating set.
- Perfect graph: χ(H) = ω(H) for every induced subgraph H.
- Clique cover number θ(G).
- Hereditary family.

## Formulas

Each formula also has the Chapter 2–4 definition twin and a numerical compute file.

- The edgeless graph has k^n colorings and K_n has k_(n). In particular χ(K3; 3) = 6 and χ(K3; 4) = 24.
- A tree on n vertices has k(k − 1)^{n−1} proper k-colorings. A tree on 4 vertices has 2 proper 2-colorings.
- χ(G; k) = Σ p_r(G) k_(r). The singletons give leading coefficient 1.
- For C4, p = 0, 1, 2, 1 and χ(C4; k) = k(k − 1)(k^2 − 3k + 3). Also χ(C4; 2) = 2.
- For simple G, χ(G; k) = χ(G − e; k) − χ(G · e; k). Deleting an edge of C4 leaves a tree on 4 vertices, and contracting it leaves K3.
- For simple G the coefficients alternate, with a0 = 1 and a1 = e(G). Five edges give the coefficient −5 on k^{n−1}.
- Two parallel edges have χ(G; k) = k^2 − k. For two colors the count is 2, the same as one edge, so the second coefficient is not −e(G).
- For n ≥ 2, χ(K_n − e; k) = k_(n−1)(k − n + 2). K3 minus an edge is a path on 3 vertices, with k(k − 1)^2 colorings.
- For every loopless graph, χ(G; k) = Σ_S (−1)^{|S|} k^{c(G⟨S⟩)}. The empty edge set contributes k^n.
- K4 minus one edge has polynomial k(k − 1)(k − 2)^2. At 3 colors the value is 6.
- Along a simplicial elimination ordering, χ(G; k) = Π (k − d(i)). Leaf deletion on a tree recovers k(k − 1)^{n−1}.
- The six-vertex example has d-values 0, 1, 1, 2, 3, 2 and polynomial k(k − 1)^2(k − 2)^2(k − 3). At k = 3 the value is 0.
- If G is bipartite, ω(L(G)) = Δ(G) and θ(L(G)) = β(G). A 3-regular bipartite graph has clique number 3 in its line graph.
- Greedy coloring along the reverse of a simplicial elimination ordering of a chordal graph uses ω(G) colors. A chordal graph whose largest clique is a triangle has χ = 3.

## Concepts

- χ(G) is the least k with χ(G; k) > 0.
- Colorings that rename the same partition are counted separately.
- The chromatic polynomial is well defined because a polynomial is fixed by infinitely many values.
- Colorings of G − e split into f(u) ≠ f(v), which color G, and f(u) = f(v), which color the contraction.
- Whitney's coefficient proof inducts on the number of edges.
- The second coefficient equals −e(G) only for simple graphs.
- The recurrence can be read toward edgeless graphs.
- The subset expansion is inclusion-exclusion, and it allows multiple edges.
- A cycle of length at least 4 has no simplicial vertex.
- Deleting leaves is a simplicial elimination ordering of a tree.
- A chordal graph is complete or has two nonadjacent simplicial vertices.
- A connected chordal graph has a simplicial vertex at maximum distance from x. West's induction can return a vertex of the separator; the notes repair that gap. The statement also needs connectedness.
- A simple graph has a simplicial elimination ordering exactly when it is chordal. The algorithm may delete any simplicial vertex.
- In a hereditary family, χ = ω for every member is enough to conclude that every member is perfect.
- Bipartite graphs are a hereditary family with χ = ω, so they are perfect.
- Cliques in the line graph of a bipartite graph are the stars at a vertex, so ω(L(G)) = Δ(G).
- König–Egerváry, from Chapter 3, gives α(L(G)) = θ(L(G)).
- Chordal graphs are perfect, by the greedy coloring above.

## Identification

Six questions at each difficulty. Keys were recomputed.

- The two simplicial ends of a path.
- The chords of a cycle whose edges are listed in `built`.
- The unique maximum clique of a chordal graph, a triangle with a tail.
- The vertices of the unique chordless cycle of length at least 4.
- The next simplicial vertex after the marked vertices have been deleted. One vertex remains.
- The simplicial leaf farthest from the marked root of a tree.

## Left out

- The Perfect Graph Theorem. The notes quote it from West's Chapter 8 and do not prove it. The definition of perfect is included. The claim that G is perfect exactly when α = θ on every induced subgraph is the quoted theorem, so it is not asked.
- König 1916: the edges of a bipartite graph split into Δ(G) matchings, or χ(L(G)) = Δ(G). The notes obtain it only by granting the Perfect Graph Theorem, and they point to a proof in West's Chapter 7. The proved identities ω(L(G)) = Δ(G) and α(L(G)) = θ(L(G)) are included.
- Complements of bipartite graphs are perfect. The notes reach that conclusion through the quoted Perfect Graph Theorem. Bipartite graphs themselves being perfect is proved and is included.
- Every interval graph is chordal (Exercise 22.10).
- The chromatic polynomial of K6 with one edge subdivided (Exercise 22.8).
- Comparability graphs and the count of acyclic orientations.

## Check

Validation passed with the rest of the bank.

320 question files: 112 definitions, 112 formulas, 72 concept questions, and 24 identification questions. The definition count includes the 56 formula twins. The excluded items above, the exercises, and the verification appendix have no question files.
