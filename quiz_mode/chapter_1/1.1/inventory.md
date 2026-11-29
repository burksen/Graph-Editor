# Section 1.1 inventory

Source: `add_lesson/chapters/Chapter_1/1.1.pdf` (West §1.2, Lectures 3 and 4).
Lesson items already stored for this section: `def_2_1`, `lemma_3_1`, `def_4_1`, `thm_5_3`, `thm_6_4`, `thm_8_5`.
No question files belong to this chunk.

Exercises 6.1–6.10 and 11.1–11.11 stay on the PDF. They are not quiz sources.
Starred reading: none in this section.

## Used but not proved here

- Well-Ordering Property of the positive integers. Assumed in the proof of Theorem 1.1.
- Equivalence of strong and ordinary induction. Cited from Appendix A.
- Every graph has an even number of vertices of odd degree. Proved in §1.3. Theorem 11.1 uses it to speak of exactly 2k odd vertices.

## Lecture 3 — walks, connection, and bipartite graphs

Definitions for chunk 2.

- Definition 2.1. A walk is a vertex-edge list in which each edge meets the vertices beside it. A trail repeats no edge. A u,v-path is a path with endpoints u and v. Length is the number of edges. A walk or trail is closed when its endpoints are equal.
- Convention 2.2. The one-vertex graph is the u,u-path of length 0.
- Definition 4.1. G is connected when every pair of vertices is joined by a path. The connection relation pairs vertices that are joined by a path.
- Definition 4.4. A component is a maximal connected subgraph. It is trivial when it has no edges. An isolated vertex has degree 0 and forms a trivial component. Component vertex sets are the equivalence classes of the connection relation.
- Definition 5.1. A cut-edge or cut-vertex is an edge or vertex whose deletion increases the number of components. G−e, G−M, G−v, and G−S are the results of those deletions. G[T] is the subgraph induced by T: the vertices T and every edge of G with both ends in T. A set S is independent exactly when G[S] has no edges.
- Definition 6.3. A bipartition is two disjoint independent sets whose union is V(G). An X,Y-bigraph is a bipartite graph with that bipartition.

Formulas for chunk 4.

- Proposition 4.7. An n-vertex graph with k edges has at least n−k components. This is a lower bound.

Identification for chunks 7 and 8.

- Walk, trail, and path on one drawing. A trail may repeat vertices. A path repeats neither vertices nor edges. Only a path is itself a graph.
- Components, including an isolated vertex.
- Cut-edges. In Example 4.5 the cut-edges are qr, vw, xy, and yz.
- Cut-vertices. In Example 4.5 the cut-vertices are v and y.
- Induced subgraphs. Example 5.2: {s,t,u,v} induces a kite, while G[{s,t,v,w}] is an induced P4.
- Odd cycle, and a bipartition.

Concept for chunk 5. Each item below is proved in the notes.

- Theorem 1.1. Strong induction: a true basis P(1), and a step from all earlier cases to P(n), give P(n) for every positive integer n. Basis, induction step, induction hypothesis, and induction parameter are the four names. The Well-Ordering Property is assumed, not proved.
- Remark 1.2. Ordinary induction uses only P(n−1). Strong induction uses several earlier cases. The notes treat them as equivalent and do not prove that equivalence here.
- Pitfall 2.6. Every path is a trail and every trail is a walk. Neither converse holds.
- Lemma 3.1. Every u,v-walk contains a u,v-path. The proof deletes the inside of a repeated vertex and inducts on length. A path followed by a path can fail to be a path. Containment means a sublist in order, not necessarily consecutive.
- Pitfall 4.2. Connected is for graphs and for pairs of vertices. Adjacent means an edge. Adjacent vertices are connected. Connected vertices need not be adjacent.
- Remark 4.3. Connection is an equivalence relation. Reflexive by the length-0 path, symmetric by reversal, transitive by Lemma 3.1. A graph is connected when every vertex has a walk to one fixed vertex.
- Remark 4.6. Adding an edge changes the number of components by 0 or 1. Deleting an edge does the same.
- Pitfall 4.8. Deleting a vertex can increase the number of components by more than 1. Deleting the center of K_{1,m} leaves m components.
- Theorem 5.3. An edge is a cut-edge if and only if it lies on no cycle. Both directions are proved.
- Lemma 6.1. Every closed odd walk contains an odd cycle. A closed even walk need not contain a cycle.
- Remark 6.2. If an edge appears exactly once in a closed walk, that walk contains a cycle through the edge.
- Theorem 6.4 (König, 1936). A graph is bipartite if and only if it has no odd cycle. Necessity alternates the two sets. Sufficiency colors by the parity of distance from a fixed vertex and uses Lemma 6.1.
- Remark 6.5. One odd cycle shows a graph is not bipartite. One bipartition into independent sets shows that it is.
- A connected bipartite graph has one bipartition up to swapping the sets. The notes state this and assign the proof as Exercise 6.4.

## Lecture 4 — Eulerian circuits and extremality

Definitions for chunk 3.

- Definition 7.1. The union of graphs has the union of their vertex sets and the union of their edge sets. An edge may lie in more than one graph of the union. A decomposition gives each edge to exactly one subgraph.
- Definition 8.1. A graph is Eulerian when it has a closed trail containing every edge. A circuit is a closed trail written in cyclic order. An even graph has every degree even. A vertex is odd or even with its degree.
- Convention 8.2. A loop contributes 2 to the degree of its vertex.

Formulas for chunk 4.

- Theorem 7.4. K_n is the union of k bipartite graphs if and only if n ≤ 2^k. The largest such n is 2^k.
- Proposition 9.1. A simple graph with minimum degree at least k has a path of length at least k. If k ≥ 2, it has a cycle of length at least k+1. Both are lower bounds.
- Theorem 11.1. A connected nontrivial graph with exactly 2k odd vertices decomposes into at least max{k, 1} trails, and that number is enough. The even count of odd vertices is cited from §1.3.

Identification for chunks 7 and 8.

- A cycle forced by minimum degree at least 2.
- An Eulerian graph: one nontrivial component, every degree even, and a closed trail through every edge.
- The two endpoints of a maximal path in a graph with a nonloop edge. Those endpoints are not cut-vertices.
- A trail decomposition. K_4 has four odd vertices and decomposes into two trails, not one.

Concept for chunk 6. Each item below is proved in the notes.

- Theorem 7.4. Both directions, by induction on k. The proof builds the union from smaller complete subgraphs and one biclique.
- Example 7.3. k airlines, no odd airline cycle, every city pair served: the largest city count is 2^k.
- Lemma 8.3. Minimum degree at least 2 forces a cycle, by a maximal path. Finiteness is required. The infinite path has degree 2 and no cycle.
- Theorem 8.5. Eulerian if and only if at most one nontrivial component and every degree even. Necessity counts edge ends along the circuit. Sufficiency removes a cycle and detours through the even pieces.
- Remark 8.6. Every nontrivial component of G−E(C) meets the cycle C.
- Proposition 8.7. Every even graph decomposes into cycles.
- Remark 8.8. TONCAS: the obvious necessary conditions are also sufficient. Named for Theorem 8.5 and Theorem 6.4.
- Proposition 9.1. Extremality on a maximal path.
- Proposition 9.2. A graph with a nonloop edge has at least two vertices that are not cut-vertices. They are the endpoints of a maximal path.
- Remark 9.3. Maximum means largest size. Maximal means contained in no larger object of that kind. Every maximum path is maximal. A maximal path need not have maximum length.
- Lemma 10.1. In an even graph every maximal trail is closed.
- Second proof of Theorem 8.5. A longest trail is closed and must include every edge.
- Theorem 11.1. Pair the odd vertices, add those edges, take an Eulerian circuit, and delete the added edges.
- Example 11.2. K_4 decomposes into the trail 1,2,3,4,1,3 and the edge 24.
