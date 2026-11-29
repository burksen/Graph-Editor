# Section 4.1 inventory

Source: `add_lesson/Chapters/chapter_4/4.1_cuts_and_connectivity.pdf` (Lecture 17, West §4.1).
Stored lessons: `def_4_1_kappa` through `lem_4_1_cut`.

The starred items 4.1.20–4.1.24, Exercises 17.1–17.10, and the verification appendix are not quiz sources.

κ′(K₁) = 0 is a flagged assumption in the notes, not a proved value. It has no question. Whitney's inequality is asked for graphs on at least two vertices, where the proof does not use that assumption.

## Definitions

- Separating set, or vertex cut.
- Connectivity κ(G), and k-connected.
- The convention G − S, and cut-vertex.
- Harary graph, even k.
- Harary graph, k odd and n even.
- Harary graph, k and n both odd.
- Disconnecting set of edges.
- Edge-connectivity, for a graph on at least two vertices.
- k-edge-connected.
- The bracket [S, T].
- Edge cut.
- The 3-dipole.
- Bond.
- Block.
- The four kinds of block in a loopless graph, including a block of two or more parallel edges.

## Formulas

Each formula also has the Chapter 2/3 definition twin and a numerical compute file.

- κ(G) ≤ n(G) − 1, and κ(G) ≤ n(G) − 2 when two vertices are nonadjacent. A graph on 6 vertices is at most 5, and at most 4 when it is not complete.
- κ(Kₙ) = n − 1. The case n = 5 is 4.
- κ(K_{m,n}) = min{m, n}. K_{3,3} is 3-connected and not 4-connected.
- κ(Q_k) = k. The 3-cube has connectivity 3.
- κ ≤ δ, so a k-connected graph on n vertices has at least ⌈kn/2⌉ edges. A 3-connected graph on 5 vertices has at least 8 edges.
- For 2 ≤ k < n, δ(H_{k,n}) = k and e(H_{k,n}) = ⌈kn/2⌉, and in the both-odd case vertex h has degree k + 1. H_{5,9} has minimum degree 5, 23 edges, and deg(h) = 6.
- κ(H_{k,n}) = k for 2 ≤ k < n, and H_{k,n} has the fewest edges among such graphs. H_{4,7} has connectivity 4.
- For a loopless graph on at least two vertices, κ ≤ κ′ ≤ δ. Minimum degree 3 forces κ′ ≤ 3.
- Two copies of K_m are (0, 0, m − 1). Two copies of K_m sharing a vertex are (1, m − 1, m − 1). The K_4 cases are (0, 0, 3) and (1, 3, 3). Separately, some loopless graph has (κ, κ′, δ) = (1, 2, 3), and no minimum edge cut isolates a vertex. The lecture's picture is described as K_4 − e sharing one vertex with K_4, which does not have minimum degree 3. The quiz states the triple, and the construction checked while writing the bank is a K_4 joined by two edges to a vertex of another K_4.
- A loopless 3-regular graph other than the 3-dipole has κ = κ′. K_4 has both equal to 3.
- The number of edges leaving S is the degree sum of S minus twice the number of edges inside S. Degree sum 10 and 3 inside edges leave 4 edges.
- In a simple graph, a nonempty proper set with fewer than δ edges leaving it has more than δ vertices. Minimum degree 3 and fewer than 3 edges leaving force more than 3 vertices on that shore.
- The block figure has five blocks: three copies of K_2, one K_3, and one K_4 minus an edge.

## Concepts

- κ(K_1) = 0 from the empty set, and multiple edges do not change κ.
- In K_{m,n}, deleting the smaller part leaves an independent set, and every separating set contains a whole part.
- For k ≥ 2 the cube is two copies of the previous cube joined by a perfect matching, and every separating set has size at least k.
- The neighborhood of a minimum-degree vertex is a separating set or leaves one vertex. Two copies of K_m have δ = m − 1 and κ = 0.
- The arc lemma: deleting fewer than k vertices from the even Harary graph leaves it connected, and the odd cases join the surviving runs.
- Harary's claim fails for k = 1 and n ≥ 4. H_{1,n} is disconnected, and a connected graph needs at least n − 1 edges.
- West proves the even case and leaves an exercise that treats only even n. These notes prove every parity.
- A separating set smaller than k, with k < n, yields one of size exactly k − 1.
- A minimal disconnecting set is an edge cut. Adding an edge to an edge cut can leave a disconnecting set that is not an edge cut.
- Whitney's proof needs looplessness: fully joined shores give at least n − 1 edges, and a nonadjacent pair gives a separating set no larger than the cut.
- For n ≥ 2, κ′ < δ exactly when no minimum edge cut isolates a vertex.
- The cubic equality excludes the 3-dipole, which has κ = 1 and κ′ = 3.
- When κ′ < δ, both shores of every minimum edge cut have more than δ vertices.
- In a connected graph, an edge cut is a bond exactly when deletion leaves two components.
- A block on at least three vertices is 2-connected, and a single edge is a block exactly when it is a cut-edge. Two or more parallel edges on two vertices are a block of neither kind.
- Two blocks share at most one vertex. The bowtie shares a cut-vertex.
- The blocks of a loopless graph partition the edges, and a vertex in two blocks is a cut-vertex.

## Identification

Six questions at each difficulty. Keys were recomputed.

- Every cut-vertex, from a short path to a bowtie with leaves at the shared vertex.
- The two edges of the unique minimum edge cut between two cliques.
- The unique minimum bond, which is a bridge, in a graph that also has a larger edge cut leaving more than two components.
- The vertices of the unique block on at least three vertices.
- The neighbors of a marked vertex in the cube and in Harary graphs H_{2,10}, H_{3,16}, and H_{2,20}. They form a minimum separating set.
- The unique vertex that lies in two blocks, where cliques share one vertex.

## Check

Validation passed with the rest of the bank.

308 question files: 112 definitions, 104 formulas, 68 concept questions, and 24 identification questions. The definition count includes the 52 formula twins. κ′(K₁) = 0, the starred section, the exercises, and the verification appendix have no question files.
