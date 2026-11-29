# Quiz bank

Question files live in `quiz_mode/chapter_N/section/{definitions,identification,concept,formulas}/{easy,medium,hard,extreme}/`. Chapters 1–3 are unchanged. Chapter 4 uses the same JSON shape, with the optional fields below on identification questions that need arrows or edge labels.

The quiz player is not in this folder. These fields are the data a later board tool can read. Older files omit them and stay undirected and unlabeled.

## Directed and labeled edges

An edge keeps `id`, `u`, and `v`. New fields are optional.

| Field | Meaning |
| --- | --- |
| `directed` | Boolean. When true, the edge is an arrow with tail `u` and head `v`. Absent or false means undirected. |
| `label` | String drawn on the edge, such as `1/2` for flow/capacity. |
| `capacity` | Nonnegative number. |
| `flow` | Number. When both `flow` and `capacity` are present, `0 ≤ flow ≤ capacity`. |

A question may also carry:

| Field | Meaning |
| --- | --- |
| `board` | `{ "arrows": true }` when any edge is directed, and `{ "labels": true }` when any edge has a `label`. The future board should offer the arrow tool and the label tool in those cases. |
| `marked` | Vertex ids, already used in Chapters 2 and 3. The first is the special vertex when the question has a source, a root, or the vertex `x`. |
| `built` | Edge ids already chosen. Used for the next ear in a decomposition. |

Chapter 4 identification uses these fields for flows and capacities (section 4.3) and for orientations and directed ears (section 4.2). Chapter 5 uses them for orientations whose longest directed path is the answer (Gallai–Roy–Vitaver). Chapter 7 uses `label` for an edge color. An optional `color` string is display only: it does not change the answer, and it does not by itself turn on `board.labels`.

## Faces, points, and a dual

Section 6.1 identification can ask for a face or for a marked point. The drawing uses straight edges. The validator rejects a crossing, two edges on the same pair of vertices, or a vertex in the interior of an edge.

Faces are traced from the coordinates. At each vertex the incident edges are ordered by angle. The face on the left of a directed edge is the walk that leaves by the clockwise-next edge. Its length is the number of directed edges in that walk, so a cut-edge on the boundary contributes 2. The outer face is the unique walk of negative signed area. A face id is `F:` followed by the lexicographically least rotation of its directed edges, each written `edge:tail>head`.

| Field | Meaning |
| --- | --- |
| `target` | `face` or `point`, in addition to `vertex` and `edge`. |
| `points` | `{ "id", "x", "y" }` markers. They are not vertices. Each is at least 40 units from the others and from every vertex, and none lies on the drawing. |
| `dual` | Optional second graph, drawn with the primal. Its vertices are the faces: the id of a dual vertex is the face id, a bounded face's vertex lies inside that face, and the outer face's vertex lies in the outer face. Each dual edge has `primal` equal to a primal edge id and joins the two faces on the sides of that edge. A cut-edge gives a loop (`u` and `v` are the same face). Dual edges are combinatorial; they are not checked for crossings, because a dual edge is drawn through its primal edge. |

`correct` lists face ids or point ids. The checker recomputes them from the coordinates. `built` is still a list of primal edge ids; it is not the dual.
