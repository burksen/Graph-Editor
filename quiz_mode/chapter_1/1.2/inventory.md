# Section 1.2 inventory

Source: `add_lesson/chapters/Chapter_1/1.2.pdf` (15 pages, West §1.3, two lectures).
Part I is items 1.3.1–1.3.18. Part II is items 1.3.19–1.3.33.
Lesson items already stored for this section: `prop_1_3_3`, `cor_1_3_5`, `def_1_3_7`.
The other six items in `lessons/chapter_01.json` belong to section 1.1.
No question files belong to this chunk.

Graphs in this section are finite. "Graph" permits loops and multiple edges. "Simple graph" does not.
A loop is counted twice in the degree. That convention is used by the degree-sum formula.
`d(v)` is the degree, `Delta(G)` the maximum degree, `delta(G)` the minimum degree, `N(v)` the neighborhood, `n(G)` the order, and `e(G)` the size.
`[n] = {1, ..., n}`. Write `u` adjacent to `v` for an edge.

Exercises stay on the PDF. They are not quiz sources. In particular, these proofs are pointed at and not written here: Exercise 1.3.23 (an inductive proof of the hypercube size), Exercise 1.3.29 (that the constructed subcubes are all of them), Exercise 1.3.51 (a correct induction for Mantel's theorem), Exercise 1.3.56 (an inductive proof of the looped degree-sequence characterization), and Exercise 1.3.63 (degree sequences of loopless graphs).

## Starred reading

These four items are West's optional marking. They are printed and not lectured, and nothing later depends on them. They stay on this inventory and do not add a chunk. They are not quiz sources.

- Proposition 1.3.11. For a simple graph on `n >= 3` vertices, `e(G)` is the sum of `e(G-v)` over all vertices, divided by `n-2`. The degree of `v` is that same quantity minus `e(G-v)`. For a simple graph, deleting `v` also destroys exactly `d(v)` edges.
- Conjecture 1.3.12 (Kelly and Ulam, 1942). A simple graph with at least three vertices is determined up to isomorphism by the isomorphism classes of its vertex-deleted subgraphs. The conjecture is open. The hypothesis `n >= 3` is necessary, because `K_1` and `K_2` have the same list. The notes record that the edge count and the degree list are reconstructible from Proposition 1.3.11.
- Example 1.3.26. An induction that tries to build every 3-regular connected simple graph by expansion does not prove that every such graph is free of cut-edges, and the claim is false. Figure 3 is 3-regular, connected, and simple, and it has a cut-edge. Each half is `K_4` minus an edge, together with a fifth vertex joined to the two endpoints of the missing edge. Proposition S2.4 proves that any 3-regular simple graph with a cut-edge has at least 10 vertices, so the figure is a smallest example. The cut-edge characterization used there was proved in section 1.1.
- Theorem 1.3.33 (Berge, 1973). For simple graphs on the same labeled vertex set, the degrees agree at every vertex if and only if a sequence of 2-switches transforms one graph into the other. The vertex set is labeled. Equal degree sequences, without a labeled match, are a different statement.

## Used but not proved in these notes

- The size of a union: `|A union B| = |A| + |B| - |A intersect B|`. Cited from Remark A.13. Proposition 1.3.15 uses it.
- In the Petersen graph, nonadjacent vertices have exactly one common neighbor, and the girth is 5. Cited from Proposition 1.1.38. Example 1.3.10 uses both.
- Every graph with `n` vertices and `k` edges has at least `n-k` components. Proved in section 1.1 as Proposition 4.7. Proposition 1.3.13 cites it.
- An edge is a cut-edge if and only if it lies on no cycle. Proved in section 1.1 as Theorem 5.3. Only the starred Example 1.3.26 uses it.

## Part I — counting and extremal problems

Definitions for chunk 11.

- Definition 1.3.1. The degree of `v` is the number of incident edges, with each loop at `v` counted twice. `Delta(G)` is the maximum degree and `delta(G)` is the minimum degree. `G` is regular when those two are equal, and `k`-regular when the common degree is `k`. The neighborhood `N(v)` is the set of vertices adjacent to `v`. In this convention `v` is not a member of `N(v)`.
- Definition 1.3.2. The order `n(G)` is the number of vertices. The size `e(G)` is the number of edges. An `n`-vertex graph is a graph of order `n`.
- Definition 1.3.7. The hypercube `Q_k` is the simple graph whose vertices are the `k`-tuples with entries in `{0, 1}`, with an edge when two tuples differ in exactly one coordinate. A `j`-dimensional subcube is a subgraph isomorphic to `Q_j`.
- Definition 1.3.17. The disjoint union `G+H` is the union of graphs with disjoint vertex sets. In general `mG` is `m` pairwise disjoint copies of `G`.

Formulas for chunk 13. These are the counting formulas.

- Proposition 1.3.3. The sum of all degrees equals `2e(G)`.
- Corollary 1.3.4. When `n(G) >= 1`, the average degree is `2e(G)/n(G)`, and `delta(G)` is at most that average, which is at most `Delta(G)`.
- Corollary 1.3.5. Every graph has an even number of vertices of odd degree. No graph of odd order is regular of odd degree.
- Corollary 1.3.6. A `k`-regular graph with `n` vertices has `nk/2` edges.
- Example 1.3.8. `n(Q_k) = 2^k`, the hypercube is `k`-regular, and `e(Q_k) = k*2^{k-1}`.
- Example 1.3.8. Fixing `k-j` coordinates and letting the other `j` vary produces `C(k, j)*2^{k-j}` copies of `Q_j`. The case `j = 1` is the edge count again. The notes do not prove that every subcube arises this way.
- Proposition 1.3.9. If `k > 0`, a `k`-regular bipartite graph has the same number of vertices in each part.
- Example 1.3.10. The Petersen graph has ten claws and ten 6-cycles.

Formulas for chunk 14, from this part. The rest of that chunk is in Part II.

- Proposition 1.3.13. The minimum number of edges in a connected graph with `n` vertices is `n-1`.
- Proposition 1.3.15. A simple `n`-vertex graph with `delta(G)` at least `(n-1)/2` is connected.
- Remark S1.4. Because the minimum degree is an integer, that hypothesis is the same as `delta(G)` at least `floor(n/2)`. The least such degree that forces an `n`-vertex simple graph to be connected is `floor(n/2)`. The largest minimum degree of a disconnected `n`-vertex simple graph is `floor(n/2)-1`.

Identification for chunks 17 and 18.

- A vertex of a stated degree, with a loop on the board so that the loop contributes 2.
- A neighbor of a named vertex. A non-neighbor is present, and a loop at the named vertex does not make that vertex its own neighbor.
- A vertex of maximum degree, and a vertex of minimum degree, in one graph that is not regular.
- An odd-degree vertex, as the picture for Corollary 1.3.5.
- An even-parity vertex of `Q_2` or `Q_3`. Parity is the parity of the number of 1s.
- An edge of a drawn cube. One extra edge joins two tuples that differ in more than one coordinate, and that edge is the wrong click.
- An edge of one named 2-dimensional subcube of `Q_3`. Figure 1 fixes the last coordinate: the front square is one subcube and the back square is the other.
- An edge of one copy in a disjoint union. The board also contains an edge of another copy.
- A claw in the Petersen graph, and an edge of a 6-cycle. The count of each is 10. The drawing uses the standard Petersen graph: order 10, 3-regular, girth 5.

Concept for chunk 15. Each item below is proved in the notes, except the citations marked in the item.

- Proposition 1.3.3. Each edge contributes 2 to the degree sum. A non-loop contributes 1 at each end. A loop contributes 2 at its one vertex.
- Corollary 1.3.4. The average of a nonempty finite list lies between the minimum and the maximum.
- Corollary 1.3.5. The degree sum is even, even degrees contribute even amounts, and the number of odd summands is even. An odd regular degree on every vertex forces even order.
- Remark S1.1. Degree and neighborhood size agree on a simple graph. A loop adds 2 to the degree and nothing to the neighborhood. A multiple edge adds its multiplicity to the degree and one neighbor. For a simple graph, `e(G)-e(G-v) = d(v)`. A loop is one edge and two units of degree, so that identity needs simplicity. Proposition 1.3.15 uses `|N(u)| = d(u)` and therefore needs simplicity. Proposition 1.3.11 uses the simple-graph identity.
- Example 1.3.8. Every edge of `Q_k` changes one coordinate and changes the parity of the number of 1s. The even vertices and the odd vertices are independent sets, so `Q_k` is bipartite.
- Example 1.3.8. A neighbor is obtained by changing one of the `k` coordinates, and different coordinates give different neighbors.
- Example 1.3.8. The subgraph induced by a coordinate fixing is a subcube, because two of its vertices are adjacent exactly when the free coordinates differ in one position.
- Example 1.3.8. `Q_k` is two copies of `Q_{k-1}`, with 0 appended to one copy and 1 to the other, and with an edge between copies when the first `k-1` coordinates agree. `Q_0` is the one-vertex graph. The inductive write-up of the size formula is Exercise 1.3.23 and is not given here.
- Proposition 1.3.9. Every edge has one end in each part, so the size is `k` times either part size. Cancel `k` because `k > 0`. The two counts use that the parts cover every vertex.
- Remark S1.2. The hypothesis `k > 0` cannot be dropped. The edgeless graph is 0-regular and bipartite under every partition, including unbalanced ones. A bipartite graph has no loop.
- Example 1.3.10. Claws and 6-cycles of the Petersen graph are in bijection. A 6-cycle is induced because the girth is 5. Each of its vertices has one neighbor off the cycle, the three opposite pairs give three distinct common neighbors, and the tenth vertex is adjacent to all three of those. Deleting a claw leaves a 2-regular graph on six vertices, which the girth forces to be one 6-cycle. The common-neighbor fact and the girth are input from Proposition 1.1.38 and are not proved in these notes.
- Remark S1.3. The tenth vertex is where the order 10 enters the forward direction. The six edges leaving the claw reach distinct vertices because a repeated neighbor would make a 4-cycle or a multiple edge.
- Remark 1.3.14. A minimum has two parts: the value is at least the claimed number for every object in the class, and some one object attains it. A maximum reverses the inequality. One example does not prove the bound. A bound with no example may fail to be sharp.
- Proposition 1.3.13. Fewer than `n-1` edges leaves at least two components, by the bound proved in section 1.1. The path `P_n` is connected and has `n-1` edges.
- Proposition 1.3.15. Nonadjacent vertices in a simple graph have a common neighbor when the minimum degree is at least `(n-1)/2`, because their neighborhoods together hold at most `n-2` vertices and the union formula supplies an overlap of at least 1. The union formula is not proved in these notes. A path of length at most 2 then joins every pair.
- Example 1.3.16. The disjoint union of `K_floor(n/2)` and `K_ceil(n/2)` has minimum degree `floor(n/2)-1` and is disconnected. The hypothesis of Proposition 1.3.15 cannot be weakened. Floors and ceilings give one family for every `n`.
- Example 1.3.18. If `G` and `H` are connected, the components of `G+H` are `G` and `H`. The graph of Example 1.3.16 is that disjoint union of two cliques. Also `K_m + K_n = K_{m,n}`, and `mK_2` is `m` pairwise disjoint edges.

## Part II — switching, Mantel, and graphic sequences

Definitions for chunk 12.

- Definition 1.3.22. `G` is `H`-free when `G` has no induced subgraph isomorphic to `H`.
- Definition 1.3.27. The degree sequence is the list of vertex degrees, usually written in nonincreasing order `d_1 >= ... >= d_n`.
- Definition 1.3.29. A graphic sequence is a list of nonnegative integers that is the degree sequence of some simple graph. A simple graph with that degree sequence realizes the list.
- Definition 1.3.32. A 2-switch replaces edges `xy` and `zw` by the edges `yz` and `wx`, and it is available only when `yz` and `wx` are absent. The result stays simple. Figure 4 draws the two old edges solid and the two new edges dashed.

Formulas for chunk 14, continued.

- Theorem 1.3.19. Every loopless graph `G` has a bipartite subgraph with at least `e(G)/2` edges.
- Remark 1.3.21. In a graph `G`, the maximum number of edges in a bipartite subgraph equals `e(G)` minus the minimum number of edges that meet every odd cycle.
- Theorem 1.3.23 (Mantel, 1907). The maximum number of edges in an `n`-vertex triangle-free simple graph is `floor(n^2/4)`.
- Proposition 1.3.28. Nonnegative integers `d_1, ..., d_n` are the degrees of some graph if and only if their sum is even. Loops are required for the sufficiency. The list `(2, 0, 0)` is not the degree sequence of a loopless graph.

Identification for chunks 17 and 18, continued.

- An edge of the bipartite subgraph in Example 1.3.20. The graph is the join `(2K_2) join (2K_2)`: edges `ag` and `bh`, edges `ce` and `df`, and all 16 edges between `{a, b, g, h}` and `{c, d, e, f}`. It is 5-regular on 8 vertices and has 20 edges. The parts `{a, b, c, d}` and `{e, f, g, h}` keep 12 cross edges, and the algorithm stops there. The parts `{a, b, g, h}` and `{c, d, e, f}` keep all 16 cross edges. The four edges inside the two copies of `2K_2` are the wrong clicks for that larger subgraph.
- An edge of the balanced complete bipartite graph `K_floor(n/2),ceil(n/2)`. The board also has one edge inside a part, and that edge is the wrong click.
- The four edges of a drawn `C_4`. A chord is present and is the wrong click: the induced subgraph on the four vertices is the cycle, while a spanning path is a subgraph and is not induced. The `C_4` and `P_3` sentence in Remark S2.2 is not the picture. Under the path notation of section 1.1, three vertices of `C_4` induce `P_3`.
- The two edges removed by one 2-switch, with the two edges that replace them present as the wrong clicks, or the reverse.
- A vertex whose degree is the first entry of a short graphic list, and a neighbor prescribed by one Havel–Hakimi step. Another vertex of smaller degree is present.

Concept for chunk 16. Each item below is proved in the notes.

- Theorem 1.3.19, algorithmic proof. From any bipartition, keep the cross edges. If a vertex has fewer than half its edges in the bipartite subgraph, move it. Each move raises the number of cross edges, so the process stops, and the degree sum then gives at least half the edges. Looplessness gives every edge a second endpoint.
- Theorem 1.3.19, extremal proof. A bipartite subgraph with the most edges cannot have a vertex with fewer than half its edges inside it, or the same move would add an edge. Finiteness replaces the iteration. The two proofs are the same switching argument.
- Example 1.3.20. The 12-edge bipartite subgraph is a place where every single move loses an edge: each vertex has 2 neighbors in its own part and 3 in the other. The 16-edge subgraph has more edges. A local move can stop short of the maximum.
- Remark 1.3.21. The edges left out of a largest bipartite subgraph meet every odd cycle, and the minimum number of edges with that property is the gap `e(G)` minus that maximum.
- Remark S2.2. One convention of `H`-free forbids an induced copy. Another forbids any subgraph isomorphic to `H`. The two agree when `H` is complete, because a complete subgraph is induced. Triangle-free does not depend on the choice, which is why Theorem 1.3.23 does not use the induced convention. The notes name `C_4` and `P_3` as a witness that the conventions differ. That sentence is not a quiz answer: in the path notation of section 1.1, `P_3` has three vertices, and three vertices of `C_4` induce a path. Claw-free and `P_4`-free, in Exercises 1.3.19 and 1.3.55, are the induced reading and stay on the PDF.
- Theorem 1.3.23, upper bound. In a triangle-free simple graph, no two neighbors of a maximum-degree vertex `x` are adjacent, so every edge meets the `n-k` vertices outside `N(x)`. The size is at most `(n-k)k`. Moving one vertex from the part of size `k` to the other part changes the biclique size by `2k-1-n`. The maximum is `floor(n^2/4)`, at `k = floor(n/2)` or `k = ceil(n/2)`.
- Theorem 1.3.23, attainment. `K_floor(n/2),ceil(n/2)` is bipartite, hence triangle-free, and has `floor(n^2/4)` edges.
- Remark S2.3. The same bound is `k(n-k) = (n^2 - (n-2k)^2)/4`, which is at most `floor(n^2/4)`. This is another route through the displayed step. The switching computation is the one used again for Turán's theorem.
- Example 1.3.24. The attempted induction of Mantel's theorem only builds triangle-free graphs that contain the extremal graph of the smaller order. It does not consider an arbitrary triangle-free graph of the larger order. The repair is Exercise 1.3.51 and is not written here.
- Remark 1.3.25. For an implication proved by induction on `n`, pass from an arbitrary graph `G` satisfying the hypothesis down to a smaller graph `G'`. The induction hypothesis crosses from `G'` to its conclusion, and the two vertical implications are the work. With more than one object at each `n`, starting from the smaller object and building upward can miss an object.
- Proposition 1.3.28. Necessity is the degree-sum formula. Sufficiency pairs the odd values, joins each pair by an edge, and places `floor(d_i/2)` loops at each vertex. The same statement for loopless graphs is Exercise 1.3.63 and is not proved here. An inductive proof of this proposition is Exercise 1.3.56 and is not written here.
- Example 1.3.30. `K_2 + K_1` realizes `1, 0, 1`. A new vertex joined to the vertices of degrees 1 and 0 realizes `2, 2, 1, 1`. The list `3, 3, 3, 3, 3, 2, 2, 1` reduces, after reordering, through `3, 2, 2, 2, 2, 2, 1` and `2, 2, 1, 1, 1, 1` to `1, 1, 1, 1, 0`. The last list is graphic, and putting the deleted vertices back realizes the original list. The realization is not unique.
- Theorem 1.3.31, sufficiency (Havel 1955, Hakimi 1962). For `n > 1` and `Delta = d_1`, delete `d_1` and subtract 1 from the next `Delta` entries. A realization of the new list, plus a vertex joined to the vertices that came from those `Delta` entries, realizes the old list. The only graphic list of length 1 is `(0)`.
- Theorem 1.3.31, necessity. Start from a vertex `w` of degree `Delta` and a set `S` of `Delta` other vertices carrying the next degrees. While a neighbor of `w` lies outside `S`, Lemma S2.5 supplies a 2-switch that puts one more vertex of `S` into the neighborhood and preserves every degree. Deleting `w` then realizes the reduced list.
- Lemma S2.5. In a simple graph, if `w` is adjacent to `z`, `w` is not adjacent to `x`, and `d(x) >= d(z)`, then some vertex `y` outside `{w, x, z}` is adjacent to `x` and not to `z`. The count excludes `z` itself: a neighbor of `x` that is not a neighbor of `z` still has to be chosen from the set that omits `z`.
- Remark S2.7. The deletion is undefined when `Delta >= n`, and a simple graph on `n` vertices has maximum degree at most `n-1`, so the test reports that the list is not graphic. A negative entry also means the list is not graphic. The reduced list need not be sorted, so the next step reorders it. The sum of the reduced list equals the old sum minus `2*Delta`, so the two lists have the same parity.
- Definition 1.3.32, consequences. A 2-switch preserves every degree, and it is reversible by a 2-switch on the same four vertices. The swap in the proof of Theorem 1.3.31 is a 2-switch on the edges `wz` and `xy`.

## Later chunks

- Chunk 11 writes the Part I definitions.
- Chunk 12 writes the Part II definitions.
- Chunk 13 writes the counting formulas.
- Chunk 14 writes the extremal and graphic formulas.
- Chunk 15 writes the Part I concept questions.
- Chunk 16 writes the Part II concept questions.
- Chunk 17 writes easy and medium identification.
- Chunk 18 writes hard and extreme identification.
- Chunk 19 checks section 1.2.
