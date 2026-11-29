# Section 6.1 inventory

Source: `add_lesson/Chapters/chapter_6/6.1-planar-graphs-1.pdf` (Lecture 23, West §6.1).
Stored lessons: `lessons/chapter_06.json`.

There is no 6.2 or 6.3 in the notes. Exercises 23.1–23.11 and the verification appendix are not quiz sources.

## Definitions

- Curve, and polygonal curve.
- Drawing.
- Crossing.
- Planar graph, and planar embedding.
- Plane graph.
- Region.
- Faces: the maximal regions containing no point of the drawing. Exactly one is unbounded.
- Outer face: the unique unbounded face.
- Conflicting chords: four distinct endpoints that alternate around a cycle.
- Dual G*.
- Face length. A cut-edge on the boundary contributes 2.
- Outerplanar graph.
- Outerplane graph.
- Maximal planar graph.
- Triangulation.
- Maximal plane graph.
- Regular polyhedron: connected, k-regular, every face of length l, with k, l ≥ 3.

## Formulas

Each formula also has a definition twin and a numerical compute file.

- K5 and K3,3 are not planar. The conflict graph of the five chords of K5 is a 5-cycle, and the three chords of K3,3 pairwise conflict. At most two of the five chords lie inside a spanning cycle, and at most two lie outside.
- K4* is isomorphic to K4, the dual of the cube is K2,2,2, and the paw's dual has 2 vertices and 4 edges. The pendant edge gives a loop.
- One graph has face lengths 3, 6, 7 in one embedding and 3, 4, 9 in another. Both lists sum to 16, and the graph has 8 edges.
- The face lengths sum to 2e. The paw has lengths 3 and 5, summing to 8.
- An edge set is a cycle if and only if the dual edges form a bond. If H is the spanning subgraph, the dual minus those edges has 1 + |D| − n + c(H) components. For a drawn 4-cycle that number is 2.
- A plane graph is bipartite if and only if every face has even length, and if and only if the dual is Eulerian. A drawn 4-cycle has both faces of length 4.
- K4 and K2,3 are planar and not outerplanar. K2,3 has 5 vertices, so a spanning cycle would have odd length.
- Every simple outerplanar graph has a vertex of degree at most 2, and a connected one on at least 4 vertices has two nonadjacent such vertices. A cycle has minimum degree 2.
- Euler: n − e + f = 2 when the plane graph is connected, and n − e + f = k + 1 with k components. A triangle gives 3 − 3 + 2 = 2.
- A simple planar graph on at least 3 vertices has at most 3n − 6 edges, and at most 2n − 4 when it is triangle-free. K4 meets 3·4 − 6 = 6. A 4-cycle meets 2·4 − 4 = 4.
- K5 has 10 edges, more than 9. K3,3 has 9 edges, more than 8.
- For a simple plane graph on at least 3 vertices, e = 3n − 6, being a triangulation, and being a maximal plane graph are equivalent, and then f = 2n − 4. K4 has 4 faces.
- The pairs (k, l) with k, l ≥ 3 and (k − 2)(l − 2) < 4 are (3, 3), (3, 4), (4, 3), (3, 5), and (5, 3). The tetrahedron has 4 vertices, 6 edges, and 4 faces.

## Concepts

- Conflicting chords do not both lie inside a cycle, and do not both lie outside.
- How the chords of K5 and of K3,3 fail to fit.
- Euler's formula is a second proof that K5 and K3,3 are nonplanar.
- A cut-edge becomes a loop in the dual, and several shared edges become multiple edges.
- The two embeddings with face lengths 3, 6, 7 and 3, 4, 9 have nonisomorphic duals.
- A proper coloring of the dual colors the faces so that faces sharing an edge differ. The four-color theorem is not asked.
- The cycle-bond proof uses Euler's formula on the spanning subgraph. West left the acyclic case as an exercise; the notes supply the count.
- Even face lengths make every cycle even, because the sum inside the cycle counts each cycle edge once.
- Dual degrees are the face lengths, so the dual is Eulerian exactly when every face is even.
- K2,3 has no spanning cycle of length 5, and the two chords of K4 would both lie inside the outer cycle.
- The outerplanar proof uses lobes at a cut-vertex, or a chord of the outer cycle.
- Euler's formula inducts on e − n + 1. Deleting a cycle edge drops the number of faces by 1. West's contraction argument needs an extra fact about the number of faces.
- Every embedding of a connected planar graph has the same number of faces.
- A simple triangle-free plane graph has faces of length at least 4. The bound 2n − 4 needs n ≥ 3; K2 is the reason.
- Cut-edges used to join components create no triangle.
- Four or more vertices on a face of a maximal plane graph would produce a planar K5.
- On 2 vertices, e = 3n − 6 does not make the empty graph a triangulation.
- kn = 2e = lf.
- A point off the drawing lies in exactly one face, and the unbounded face is the outer face.

## Identification

Six questions at each difficulty. Keys were recomputed from the coordinates. Drawings are straight and crossing-free.

- The unique face of length 4, in a square with triangular ears.
- The outer face.
- The face that contains the marked point.
- The marked points that lie inside a 4-cycle. The others lie outside.
- The unique bounded face of odd length.
- The cut-edges of a cycle with pendant edges. The dual is stored beside the graph, and each cut-edge is a loop there.

## Left out

- Facts (T1) through (T5), including the polygonal Jordan Curve Theorem. The proofs that use them are in the bank. No question asks for the statement of (T1)–(T5).
- Deletion and contraction of the dual (West 6.1.15). The notes state it in one sentence and do not prove it.
- Each Platonic pair determines a unique plane graph (Remark 23.23).
- The four-color statement, including “every planar map is 4-face-colorable.”
- A graph embeds in the plane if and only if it embeds on the sphere (West 6.1.27). The notes cite it and do not prove it.
- The outerplanarity test used only by the verification script.
- Exercises 23.1–23.11 and the verification appendix.

## Check

Validation passed with Chapters 1–6.

324 question files: 120 definitions, 104 formulas, 76 concept questions, and 24 identification questions. The definition count includes the 52 formula twins and one extra definition, the outer face, split out from the face definition. The concept count includes the point-in-a-face question. The excluded items above have no question files.
