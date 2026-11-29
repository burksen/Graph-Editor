# Section 5.2 inventory

Source: `add_lesson/Chapters/chapter_5/5.2_structure-k-chromatic-graphs.pdf` (Lecture 21, West §5.2).
Stored lessons continue in `lessons/chapter_05.json`.

Remark 5.2.4, Example 5.2.10, Application 5.2.11, Remark 5.2.21, Lemma 5.2.22 through Remark 5.2.24 (Mader), Exercises 21.1–21.12, and the verification appendix are not quiz sources.

## Definitions

- Mycielski's construction: copies u_i, an apex w, and 2n + 1 vertices.
- Triangle-free.
- The Grötzsch graph, the Mycielski graph of the 5-cycle.
- Complete multipartite graph.
- The Turán graph T_{n,r}: the complete r-partite graph on n vertices whose part sizes differ by at most 1.
- Color-critical by edge deletion, when there is no isolated vertex.
- S-lobe.
- H-subdivision.
- Branch vertex.

## Formulas

Each formula also has the Chapter 2–4 definition twin and a numerical compute file.

- If G is k-chromatic, triangle-free, and simple, then G′ is (k + 1)-chromatic, triangle-free, and simple, on 2n(G) + 1 vertices. The iterates of K2 have 5, 11, and 23 vertices and chromatic numbers 3, 4, and 5.
- The Grötzsch graph has 11 vertices and 20 edges. The Mycielski graph of K2 is the 5-cycle, with 5 vertices and 5 edges. Both counts were recomputed from the construction.
- A k-chromatic graph has at least k(k − 1)/2 edges. A 3-chromatic graph has at least 3, and K3 meets the bound.
- Among r-colorable simple graphs on n vertices, T_{n,r} is the unique graph with the most edges. On 5 vertices the bipartite maximum is K_{2,3}, with 6 edges.
- Among n-vertex simple graphs with no K_{r+1}, T_{n,r} has the most edges. On 5 vertices the triangle-free maximum is again 6.
- Deleting one edge lowers χ by at most 1. Deleting one edge of K4 leaves χ = 3.
- Kainen: if χ > k and both sides of a partition are k-colorable, then at least k edges cross. On C5, two adjacent vertices and the complementary path have 2 edges between them.
- Every k-critical graph is (k − 1)-edge-connected. K4 is 4-critical and 3-edge-connected.
- Every graph with χ ≥ 4 contains a K4-subdivision. K4 itself is one, and χ(K4) = 4.

## Concepts

- Mycielski's recoloring step. No triangle contains the apex, because its neighborhood is the independent set of copies.
- In an optimal coloring, every pair of color classes has an edge between them, or the classes could be merged.
- Moving a vertex from a larger part to a part at least two smaller increases the number of edges.
- Turán's induction uses a maximum-degree vertex and the subgraph induced by its neighbors.
- Without isolated vertices, color-critical means every edge deletion lowers χ.
- Each vertex of a k-critical graph has a proper k-coloring whose color appears only there, with every other color on a neighbor.
- The two ends of a deleted edge receive the same color in every proper (k − 1)-coloring.
- Kainen's matching comes from the König–Egerváry theorem in Chapter 3.
- A k-critical graph is connected.
- A k-critical graph has no separating clique, so a separating pair is nonadjacent.
- In Dirac's proof, connectivity 2 is repaired by a path through another lobe.
- In the 3-connected case the three paths form a K4-subdivision, and the root of the fan must lie in the critical subgraph.

## Identification

Six questions at each difficulty. Keys were recomputed.

- The unique largest part of a complete multipartite graph, including Turán graphs whose largest part is unique.
- The vertices Mycielski's construction adds to K3, K4, K5, and K6: the copies and the apex.
- The vertices of the largest S-lobe. The marked vertex is S.
- The branch vertices of a K4-subdivision. They are the degree-3 vertices.
- The two edges at the marked vertex of an odd cycle. The cycle is 3-critical and 2-edge-connected, so those edges are a minimum edge cut.
- The vertices of the unique 4-critical subgraph of K4 with a tail.

## Left out

- The closed formula for e(T_{n,r}). Its proof is Exercise 21.9. The small counts above are read off the parts in the definition.
- Uniqueness of T_{n,r} among K_{r+1}-free graphs. That uniqueness is Exercise 21.10. The proved statement, that T_{n,r} has the most edges, is included. Uniqueness among r-colorable graphs is Lemma 21.7 and is included.
- Remark 21.18: the δ ≥ 3 hypothesis and the bound of 2n − 3 edges. Both are Exercise 21.12.
- The join of two critical graphs is critical, including C_{2r+1} ∨ Ks (Exercise 21.2).
- Mycielski's construction preserves criticality (Exercise 21.6).
- A k-critical graph need not be (k − 1)-connected (Exercise 21.11). The edge-connectivity theorem is included.
- Remark 5.2.4, Example 5.2.10, Application 5.2.11, Remark 5.2.21, and Mader's theorem 5.2.22–5.2.24.

## Check

Validation passed with the rest of the bank.

216 question files: 72 definitions, 72 formulas, 48 concept questions, and 24 identification questions. The definition count includes the 36 formula twins. The excluded items above, the exercises, and the verification appendix have no question files.
