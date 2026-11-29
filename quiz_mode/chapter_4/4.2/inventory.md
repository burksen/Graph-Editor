# Section 4.2 inventory

Source: `add_lesson/Chapters/chapter_4/4.2_k-connected-graphs.pdf` (Lecture 18, West §4.2).
Stored lessons: `thm_4_2_whitney` through `thm_4_2_fan`.

The starred items 4.2.24–4.2.26, Exercises 18.1–18.10, and the verification appendix are not quiz sources.

## Definitions

- Internally disjoint paths.
- Subdivision.
- Ear: a maximal path whose internal vertices have degree 2.
- Ear decomposition, with both endpoints required to lie in the graph already built.
- Closed ear.
- Closed-ear decomposition.
- Separating set of a digraph.
- Connectivity of a digraph, including the one-vertex clause.
- Edge-connectivity of a digraph, and k-edge-connected.
- Strong orientation.
- x,y-cut and local connectivity κ(x, y).
- λ(x, y), the maximum number of pairwise internally disjoint x,y-paths.
- X,Y-path.
- λ′(x, y) and κ′(x, y).
- Line graph.
- x,U-fan.

## Formulas

Each formula also has the Chapter 2/3 definition twin and a numerical compute file.

- The Expansion Lemma. A 4-cycle is 2-connected, and a new vertex with at least two neighbors keeps the connectivity from falling below 2.
- When xy is not an edge, κ(x, y) ≥ λ(x, y). Two internally disjoint paths force κ(x, y) ≥ 2.
- Menger's theorem for nonadjacent vertices of an undirected graph: κ(x, y) = λ(x, y). On C_5 a nonadjacent pair has both numbers equal to 2.
- The edge form, for a graph or a digraph: κ′(x, y) = λ′(x, y). In K_4 both local edge numbers are 3.
- Deleting an edge xy satisfies κ(G) − 1 ≤ κ(G − xy) ≤ κ(G). Deleting one edge of K_4 drops the connectivity from 3 to 2.
- For a graph or digraph on at least two vertices, κ′ is the minimum of λ′(x, y). A path on 3 vertices has edge-connectivity 1.
- For a simple graph, κ is the minimum of λ(x, y). The 5-cycle has connectivity 2, so that minimum is 2. The equality is not claimed for multigraphs.
- A graph or digraph is k-edge-connected exactly when every nonempty proper vertex set has at least k edges leaving it. A tree on 4 vertices is not 2-edge-connected.
- The Fan Lemma. The 5-cycle gives fans of size 2.

Example 18.18 is not a formula. The notes reconstruct West's figure and say the identity with that figure cannot be checked here, so the specific values 4 and 3 are excluded.

## Concepts

- A graph on at least 3 vertices is 2-connected exactly when every two vertices have two internally disjoint paths.
- The two cases in the Expansion Lemma proof.
- The four equivalent conditions: 2-connected, internally disjoint paths, a cycle through every vertex pair, and a cycle through every edge pair.
- Subdivision preserves 2-connectivity.
- A 4-cycle plus a pendant edge is not an ear decomposition under the corrected definition.
- A graph is 2-connected exactly when it has an ear decomposition, and the algorithm grows each ear by a shortest path.
- The bowtie is 2-edge-connected but not 2-connected. A graph on at least two vertices is 2-edge-connected exactly when it has a closed-ear decomposition. The cut-edge characterization used here is West's Theorem 1.2.14, proved in Chapter 1.
- A directed open ear or a directed closed ear keeps a strong digraph strong.
- Robbins' theorem, and the algorithm that orients a closed-ear decomposition.
- A k-edge-connected orientation forces the underlying graph to be 2k-edge-connected. Nash-Williams' converse is cited without proof and is not asked.
- κ(x, y) is defined only when xy is not an edge.
- The two cases of the undirected Menger proof. The digraph vertex form is asserted in the notes by "the same proof" and is not written out, so it is not asked.
- The line-graph reduction and the Key Lemma.
- Deleting one edge lowers connectivity by at most 1 and does not raise it.
- Edge-connectivity is the minimum of λ′, and for a simple graph connectivity is the minimum of λ.
- The 3-dipole has λ(x, y) = 3 and κ = 1, so the simple-graph hypothesis matters.
- A fan truncates Menger paths at the first vertex of U, and the hypothesis is not applied to a vertex already in U.
- Every 2-connected graph is 2-edge-connected, and the bowtie shows the converse fails.

## Identification

Six questions at each difficulty. Keys were recomputed. Directed edges use the fields in `quiz_mode/README.md`.

- The edges of the unique maximum set of internally disjoint x,y-paths. A chord and pendant edges are not in that set.
- The unique minimum x,y-cut, a single vertex that every x,y-path uses.
- The next ear outside a built cycle. The extreme graph is a directed cycle plus one directed chord.
- The unique minimum x,y-edge-cut. It has three edges. The unique x,y-vertex-cut in the same graph has size 2.
- The edges that block a strong orientation: the bridges of an oriented graph.
- The edges of an x,U-fan from the marked vertex x to the marked set U.

## Check

Validation passed with the rest of the bank.

268 question files: 100 definitions, 72 formulas, 72 concept questions, and 24 identification questions. The definition count includes the 36 formula twins. Nash-Williams' converse, the unwritten digraph vertex form of Menger, Example 18.18, the starred section, the exercises, and the verification appendix have no question files.
