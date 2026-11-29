# Section 3.1 inventory

Source: `add_lesson/Chapters/chapter_3/3-1-matchings-and-covers.pdf` (Lecture 13, West §3.1).
Stored lessons: `def_3_1_match` through `cor_3_1_alpha`.

Dominating sets, West 3.1.25–3.1.34, are omitted and are not a quiz source. Exercises 13.1–13.8 stay on the PDF.

## Definitions

- Matching, saturated and unsaturated vertices, perfect matching, size.
- Maximal and maximum. Maximal means not properly contained in another matching.
- Alternating path and augmenting path. A single unsaturated vertex is not an augmenting path.
- Symmetric difference.
- Vertex cover.
- Independent set. A loop forbids its vertex.
- Edge cover. One exists exactly when there is no isolated vertex. The notes also fix the names α, α', β, and β'.

## Formulas

- K_{n,n} has n! perfect matchings. For n = 4 the count is 24.
- K_{2n} has (2n)! / (2^n n!) perfect matchings. K_4 has 3. The empty matching on no vertices is counted as 1 in the recurrence, and the quiz uses the n = 2 case.
- A complete graph of odd order has no perfect matching. K_5 has 0.
- On the 5-cycle the maximum matching has 2 edges and a minimum vertex cover has 3 vertices.
- The independence number and the vertex-cover number add to the number of vertices. Independence 2 on 6 vertices gives cover 4.
- With no isolated vertex, the matching number and the edge-cover number add to the number of vertices. Matching number 2 on 6 vertices gives edge cover 4.
- A k-regular bipartite graph, k positive, has a perfect matching, so the parts have equal size. A 3-regular part of size 4 forces the other part to have size 4.

## Identification

- Edges that lie in some maximum matching of a path. The alternating edges that complete a maximum matching are the correct clicks.
- The centre of a star, which is the unique vertex in every minimum vertex cover.
- The part containing a marked vertex, in K_2 and then in K_{2,n}.
- The odd-degree vertices of a triangle with a tail.
- The unique maximum-degree vertex of a clique with a pendant edge.

## Concepts

- P_4 is the smallest graph with a maximal matching that is not maximum.
- Switching along an augmenting path raises the size by 1.
- The symmetric difference of two matchings is paths and even cycles.
- Berge: maximum exactly when there is no augmenting path.
- Hall's condition, and the argument allows multiple edges.
- A matching is at most as large as a vertex cover. Equal sizes mean both are optimal.
- König–Egerváry for bipartite graphs. The 5-cycle shows the equality needs that hypothesis.
- The star decomposition used inside Gallai's proof, and the separate loop case. West's write-up fails for a component that is a single loop. The notes repair it, and the identity still holds: on one looped vertex the numbers are 0 and 1.
- In a bipartite graph with no isolated vertex, α = β'.
- A matching meets an even number of vertices. Even order does not by itself give a perfect matching.

## Check

Validation passed with the rest of the bank.

196 question files: 64 definitions, 56 formulas, 56 concept questions, and 20 identification questions. Every identification key was recomputed, including the matching edges and the vertices common to every minimum cover. Dominating sets and the exercises have no question files.
