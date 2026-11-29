# Section 2.2 inventory

Source: `add_lesson/Chapters/chapter_2/2-2-spanning_trees-2.pdf` (West §2.2, one lecture).
Stored lessons: `def_2_2_1`, `lemma_2_2_4`, `thm_2_2_cayley`, `cor_2_2_degrees`, `def_2_2_contract`, `prop_2_2_recur`, `thm_2_2_mtt`, `def_2_2_grace`, `thm_2_2_rosa`.

The note proves the Matrix Tree Theorem, including the two linear-algebra facts it needs, and the stored lesson includes it. West lists that section as optional. The quiz uses the proved statement and says so. Branchings, the directed matrix-tree theorem, the BEST theorem, and de Bruijn cycles are the optional part that these notes omit. They are not quiz sources. Caterpillars appear in the exercises, not as a proved definition in the lecture, so they are not quiz sources. Exercises 5.1–5.20 stay on the PDF.

## Definitions

- Prüfer code, including the rule that the code records the neighbor of the deleted leaf.
- The leaves are the vertices missing from the code.
- Contraction of an edge with two distinct ends. A parallel edge becomes a loop.
- Laplacian of a loopless graph.
- Every cofactor equals the number of spanning trees, after loops are removed.
- Graceful labeling.

## Formulas

- Cayley's formula: n^(n − 2) trees on n labeled vertices, for n at least 2. On 4 vertices the count is 16. One vertex is taken to be 1 tree.
- The code has length n − 2. On 6 vertices the length is 4.
- Vertex x appears deg(x) − 1 times. A degree-4 vertex appears 3 times.
- Positive degrees adding to 2n − 2 are realized by (n − 2)! / product (d_i − 1)! trees. Degrees 3, 1, 1, 1 on 4 vertices give 1 tree.
- Rosa's theorem: a graceful tree with m edges decomposes K_{2m+1} into 2m + 1 copies. For m = 3 that is 7 copies of the tree in K_7.
- One vertex with one loop has 1 spanning tree. Deletion plus contraction would add to 2, so the recurrence excludes loops.
- One edge with a loop left in the degree has 1 spanning tree, but the spoiled cofactor is 3.

## Identification

- Leaves of a path, read as the vertices absent from the Prüfer code.
- The unique maximum-degree vertex, which appears most often in the code.
- A loop, which must be removed before the Laplacian is built.
- The edge of largest label difference in a star labeled 0, 1, 2, ....
- An edge that lies in every spanning tree: a pendant edge, then the bridge between two copies of K_6.

## Concepts

- The least vertex missing from a code is the leaf joined to the first entry.
- Two vertices give the empty code. One vertex is counted as 1.
- Deletion-contraction, and restoring the contracted edge.
- Laplacian row sums are 0, and equal cofactors give the spanning-tree count. The notes prove both linear-algebra steps.
- Rosa's rotation uses the cyclic group of odd order 2m + 1.
- A tree uses each graceful label once.
- Ringel's conjecture and the Graceful Tree Conjecture are stated as conjectures and are not proved here.

## Check

Validation passed with the rest of the bank.

180 question files: 56 definitions, 56 formulas, 48 concept questions, and 20 identification questions. The two conjectures are marked unproved. The optional branching material and the exercises have no question files.
