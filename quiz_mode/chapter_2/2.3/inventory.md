# Section 2.3 inventory

Source: `add_lesson/Chapters/chapter_2/2-3-optimizations_on_trees.pdf` (West §2.3).
The exercise page is headed Lecture 13, and the question files use that number.
Stored lessons: `def_2_3_mst`, `def_2_3_kruskal`, `thm_2_3_kruskal`, `def_2_3_length`, `lemma_2_3_subpath`, `def_2_3_dijkstra`, `thm_2_3_dijkstra`, `cor_2_3_sptree`, `def_2_3_bfs`, `thm_2_3_bfs`, `def_2_3_postman`, `lemma_2_3_tours`, `lemma_2_3_oddpaths`, `thm_2_3_postman`.

The optional part of §2.3, "Trees in Computer Science," was omitted at the instructor's request and is not a quiz source. Exercises 3.1–3.15 stay on the PDF. Prim's algorithm is an exercise, not a quiz source.

## Used but not proved here

- The minimum-weight pairing of the odd vertices is used in the postman theorem and is not proved in these notes.
- Even degrees yield an Eulerian circuit only when the graph is connected. That connectivity hypothesis is the Eulerian theorem from section 1.1.
- Breadth-first distances on unweighted graphs are West Exercise 2.3.17, and these notes prove them.

## Definitions

- Minimum spanning tree.
- Kruskal's algorithm. A loop is rejected. Ties may be broken in any order.
- Weighted distance. From this section on, weights are nonnegative unless a counterexample says otherwise. A loop lies on no path.
- Dijkstra's algorithm and an S-direct path.
- Breadth-first search.
- Postman tour and the Chinese Postman Problem.

## Formulas

- Kruskal's algorithm returns a spanning tree, so on 6 vertices it returns 5 edges.
- On the triangle with weights 2, 3, and −2, the algorithm sets t(a) = 2 while the path u, b, a has length 1. Negative weights are outside the theorem.
- Exactly two odd vertices: add their distance to w(G). Weight 10 and distance 4 give a tour of length 14.
- No odd vertex: the tour has length w(G). Weight 10 gives length 10.
- In a connected graph the largest finite breadth-first value is the eccentricity. On the path of 5 vertices an endpoint has eccentricity 4.

## Identification

- The two odd vertices of a path, which are the postman pair.
- The vertex farthest from a marked endpoint.
- An edge that lies on every path between two marked vertices.
- The centre of a star.
- The unique minimum-degree vertex of a clique with a pendant edge.

## Concepts

- Accepted Kruskal edges keep the partial graph a forest.
- A different tie order can return a different minimum tree.
- The exchange along the new cycle does not raise the weight.
- A shortest path restricts to a shortest subpath, and the proof uses nonnegative weights.
- Adding v freezes d(u, v). Vertices left outside S are at infinite distance.
- Predecessor edges form a shortest-path tree when every vertex is reachable.
- In a simple graph the breadth-first tree path is induced. A digraph or a repeated edge can put an extra edge on that path.
- Some shortest postman tour duplicates each edge at most once.
- 2k odd vertices pair by k edge-disjoint paths.
- The minimum pairing is not proved here.
- Positive weights forbid a cycle in an optimal duplication. A zero weight allows one.
- Even degrees give an Eulerian circuit only in a connected graph.

## Check

Validation passed with the rest of the bank.

168 question files: 48 definitions, 40 formulas, 60 concept questions, and 20 identification questions. The negative-weight counterexample and the unproved pairing step are marked. The omitted computer-science section and the exercises have no question files.
