# Section 2.1 inventory

Source: `add_lesson/Chapters/chapter_2/2-1-trees_and_distance.pdf` (West §2.1, Lectures 9 and 10).
Stored lessons: `def_1_1`, `lemma_2_1`, `thm_3_1`, `cor_4_1`, `prop_5_5`, `def_7_1`, `thm_8_1`, `def_9_1`, `thm_9_2`, `def_10_1`, `thm_10_3`, `cor_10_6`.

Section 11, Bridg-it and edge-disjoint spanning trees, is optional and is not used later. It is not a quiz source. Exercises 6.1–6.7 and 11.1–11.8 stay on the PDF.

## Used but not proved here

- An edge is a cut-edge exactly when it lies on no cycle, and a graph is bipartite exactly when it has no odd cycle. Both are proved in section 1.1.
- The Erdős–Sós conjecture is open in these notes. The notes also flag an unchecked attribution involving Ajtai, Komlós, and Szemerédi, and that attribution is not a quiz answer.
- Strengthening the complement-diameter hypothesis to diameter at least 4 is Exercise 2.1.15 and is not proved here.
- The centre of a general graph can be disconnected. That is an exercise, not a quiz answer.

## Lecture 9 — trees

Definitions.

- Acyclic, forest, tree, leaf, spanning subgraph, spanning tree. Definition 1.1.

Formulas.

- A tree on n vertices has n − 1 edges. On 6 vertices that number is 5.
- Every tree on at least two vertices has at least two leaves. On 7 vertices the bound is 2.
- A forest on n vertices with k components has n − k edges. On 8 vertices and 3 components that number is 5.
- Proposition 6.1. A tree with k edges embeds in every simple graph of minimum degree at least k. The numerical question uses k = 3. Simplicity is required, and K_k shows that minimum degree k − 1 is not enough.

Identification.

- Leaves of a path.
- Edges that lie on a cycle, against the bridges of a tail.
- Cut-edges: a pendant edge, then the bridge between two cliques.
- Cut-vertices: the internal vertices of a 5-vertex path, then the shared vertex of two cliques.
- The part containing the centre of a star.

Concepts, all proved in the notes except the marked conjecture.

- The endpoints of a maximal path in an acyclic graph are leaves.
- Deleting a leaf leaves a tree.
- Any two of connected, acyclic, and n − 1 edges imply the third.
- The unique-path characterization needs a loopless graph. Pitfall 3.2.
- Every tree edge is a cut-edge. The cut-edge characterization is cited from section 1.1.
- Adding one edge creates one cycle.
- Every connected graph has a spanning tree.
- One exchange serves both spanning trees. Proposition 5.5.
- Deleted edges must lie on a cycle of the current graph. Pitfall 3.4.
- The embedding host must be simple, and the degree bound is sharp.
- Every tree is bipartite. Cited from section 1.1.
- A tree is a path exactly when its maximum degree is at most 2. West's printed bound of 2 fails for the two smallest paths.
- Every component of a forest is a tree.
- The Erdős–Sós conjecture, marked open.

## Lecture 10 — distance

Definitions.

- Distance, including the infinite case. Eccentricity, radius, diameter. Definition 7.1.
- Centre. Definition 9.1. The centre is the whole graph exactly when the radius equals the diameter.
- Wiener index. Each unordered pair is counted once. Definition 10.1.

Formulas.

- The star alone minimizes the Wiener index, at (n − 1)^2. The star on 5 vertices has index 16.
- The path alone maximizes it, at (n + 1)n(n − 1)/6. The path on 4 vertices has index 10.
- A connected graph has Wiener index at least n(n − 1)/2, with equality exactly for the complete graph. K_5 has index 10.
- If a simple graph has diameter at least 3, the complement has diameter at most 3.
- The radius is at most the diameter. The path on 6 vertices has radius 3 and diameter 5.

Identification.

- The centre of a path, which is the middle vertex.
- Peripheral vertices of a triangle with a tail.

Concepts.

- The complement of a diameter-at-least-3 graph has a hub pair, and the bound 3 is attained by the path on 4 vertices.
- Jordan's theorem: the centre of a tree is one vertex or one edge.
- Deleting every leaf drops the remaining eccentricities by 1, and a leaf has greater eccentricity than its neighbor.
- The star and the path are the unique Wiener extremes.
- Distances do not rise when an edge is added.
- Equality in the complete-graph bound holds exactly for a complete graph.

## Check

`python3 quiz_mode/tools/validate.py` passed for this section with the rest of the bank.

280 question files: 84 definitions, 72 formulas, 96 concept questions, and 28 identification questions. Each formula points at the definition of the same difficulty. Easy has one blank, medium has more, hard is a shorter prompt with at least as many blanks, and extreme is the term followed by one blank. Identification keys were recomputed from the stored graphs. The optional Bridg-it section and the exercises were not given question files.
