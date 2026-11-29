# Chapter 6 chunk plan

Chapter 6 in these notes is section 6.1 only. Lectures 24 and 25 (West 6.2 and 6.3) have no PDF and no lesson items, so there is no 6.2 or 6.3 bank.

Source: `add_lesson/Chapters/chapter_6/6.1-planar-graphs-1.pdf` (Lecture 23, West §6.1). Stored lessons: `lessons/chapter_06.json`.

Nine chunks.

1. Inventory for 6.1.
2. Definitions: curves, drawings, crossings, planar and plane graphs, regions, faces, the outer face, conflicting chords, the dual, face length, outerplanar and outerplane graphs, maximal planar graphs, triangulations, maximal plane graphs, and regular polyhedra.
3. Formulas through duals, face lengths, and outerplanar graphs.
4. Formulas from Euler's formula through the five regular polyhedra.
5. Concepts on drawings, duals, and bipartite plane graphs.
6. Concepts on outerplanar graphs, Euler's formula, edge bounds, and polyhedra, including which face contains a point.
7. Identification, easy and medium.
8. Identification, hard and extreme.
9. Check for 6.1.

## Counts

A formula fact is a definition twin, a symbolic formula, and a numerical compute file, four difficulties each. Identification is six questions at each difficulty. The bank has 324 question files.

## Faces and the dual

Face questions and inside/outside questions use the fields in `quiz_mode/README.md`. Face ids and the outer face are computed from the straight-line drawing. A crossing fails validation. The cut-edge questions store the dual in `dual`: one vertex per face, and a loop for each cut-edge. `built` is not used for the dual.

## Left out

The topological facts (T1) through (T5), including the polygonal Jordan Curve Theorem, are used inside the proofs and are not themselves questions. Also left out: the deletion/contraction duality (West 6.1.15), uniqueness of each Platonic plane graph (Remark 23.23), the four-color statement, the sphere/plane citation (West 6.1.27), the outerplanarity test used only in the verification script, Exercises 23.1–23.11, and the verification appendix.
