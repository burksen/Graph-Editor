# Section 4.3 inventory

Source: `add_lesson/Chapters/chapter_4/4.3_network-flow.pdf` (Lecture 19, West §4.3).
Stored lessons: `def_4_3_network` through `thm_4_3_baseball`.

Supplies and Demands, 4.3.17–4.3.21, Exercises 19.1–19.8, and the verification appendix are not quiz sources.

The Edmonds–Karp bound and the irrational non-terminating example are cited only. They have no question files. Existence of a maximum flow for real capacities is asked at the level of the notes: the feasible set is nonempty and compact, and labeling is then applied to a maximum flow. The analytic details of compactness are not asked.

## Definitions

- Network: nonnegative capacities, source s, and sink t distinct from s.
- Flow.
- f⁺(v) and f⁻(v).
- Feasible flow: capacity constraints and conservation off s and t.
- Value, f⁻(t) − f⁺(t).
- Maximum flow.
- Maximal flow: no other feasible flow dominates it on every edge and has a larger value.
- f-augmenting path.
- Tolerance.
- Source/sink cut and its capacity. Edges from T back to S do not count.
- f⁺(U) and f⁻(U).
- Ford–Fulkerson reached set and searched set.
- Integral flow.
- In contention: the other teams can be held to at most W wins.

## Formulas

Each formula also has the Chapter 2/3 definition twin and a numerical compute file.

The lecture network used for the numbers has edges su, uv, vt, sx, vx, xy, and yt. In the flow of value 1 the pairs (flow, capacity) are su (1, 2), uv (1, 1), vt (0, 2), sx (0, 2), vx (1, 2), xy (1, 1), and yt (1, 2). Augmenting on s, x, v, t has tolerance min{2, 1, 2} = 1 and produces the flow of value 2. The cut with source side {s, u, x} has capacity 2.

- Value equals flow into the sink minus flow out of the sink. The value-1 flow has 1 unit into the sink and 0 out.
- Augmenting by tolerance z raises the value by z. The lecture step raises 1 to 2.
- Net flow out of the source side of a source/sink cut equals the value.
- Weak duality: value is at most every cut capacity. Value 1 is at most capacity 2.
- The network has feasible flows of values 1 and 2, and the zero flow has value 0. The flow of value 1 is not maximum.
- The source side {s, u, x} has capacity 2, equal to the larger flow.
- Labeling finishes in at most n iterations. The lecture network has 6 vertices, so at most 6.
- In every network the maximum value equals the minimum cut capacity. On the lecture network both are 2.
- Integer capacities yield an integral maximum flow. The flow of value 2 is integral.
- An integral maximum flow is a sum of that many unit directed s,t-paths. The lecture flow of value 2 is two such paths.
- Team X is in contention exactly when every nonempty set Z of the other teams satisfies Σ(W − w_i) ≥ Σ a_{ij}. Slacks 1 and 1 with 3 games between those teams eliminate X, because 2 < 3.

## Concepts

- A feasible flow can be maximal without being maximum. The lecture flow of value 1 is the example, and another feasible flow has value 2.
- An augmenting path may use a backward edge, and the update decreases the flow on that edge.
- The value equals the net flow out of the source side, which is at most the cut capacity.
- A cut returned by labeling has saturated edges leaving, zero flow entering, and capacity equal to the value.
- Rational capacities make the algorithm terminate at a maximum flow and a minimum cut. For real capacities a maximum flow exists because the feasible set is nonempty and compact.
- Integer capacities make every tolerance a positive integer, so the returned maximum flow is integral.
- Decomposition cancels directed cycles of positive flow first, because a feasible flow may send a unit out of the sink around a cycle.
- Capacity 1 on a digraph turns a maximum flow into edge-disjoint paths and a minimum cut into a minimum edge cut, which is the digraph edge form of Menger.
- That edge form implies max-flow min-cut for rational capacities, by replacing each edge with capacity-many copies.
- Internally disjoint directed paths are modeled by splitting each intermediate vertex v into an edge v⁻v⁺ of capacity 1.
- The elimination network gives each team node capacity W − w_i from the source, and each pair node sends the remaining games to the sink.
- If W < w_i, the one-team set containing that team shows that X is already eliminated.

## Identification

Six questions at each difficulty. Keys were recomputed. Edges are directed and labeled `flow/capacity`, with `board.arrows` and `board.labels` set. See `quiz_mode/README.md`.

- Saturated edges. In the lecture flow they are uv and xy.
- The edges of the unique f-augmenting path. In the lecture flow the path is s, x, v, t.
- The edges leaving the source side of the unique minimum source/sink cut. In the lecture flow they are again uv and xy, of capacity 2. Later graphs add high-capacity detours on the sink side, which are not part of that cut.
- The edges used backward on the unique augmenting path. In the lecture flow that edge is vx.
- The vertices on the source side of the unique minimum cut. In the lecture flow they are s, u, and x.
- The teams in the unique eliminating set. Two teams have slack 1 and 3 games between them, so 2 < 3. Innocent teams with slack 5 and no games are not in the set.

## Check

Validation passed with the rest of the bank.

260 question files: 100 definitions, 88 formulas, 48 concept questions, and 24 identification questions. The definition count includes the 44 formula twins. Supplies and Demands, the exercises, the Edmonds–Karp bound, the irrational non-terminating example, and the verification appendix have no question files.
