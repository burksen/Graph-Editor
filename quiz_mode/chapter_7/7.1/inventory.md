# Section 7.1 inventory

Source: `add_lesson/Chapters/chapter_7/7.1-edge-coloring.pdf` (Lecture 26, West §7.1).

Exercises 7.1.2–7.1.31 and the verification appendix are not quiz sources. Edge colors in identification questions are stored in `label`. An optional `color` is a display name and is not part of the answer.

## Definitions

- Line graph L(G).
- k-edge-coloring.
- Proper edge coloring.
- Chromatic index χ′(G).
- Multiplicity μ(xy) and μ(G).
- Fat triangle F_k.
- Round-robin color of an edge of K_{2n}.
- 1-factorization, and 1-factorable.
- Missing-color set M(x) in a partial coloring.
- Vizing fan.
- Class 1 and Class 2.
- Overfull subgraph: n(H) odd and 2e(H) > Δ(G)(n(H) − 1).

## Formulas

Each formula also has a definition twin and a numerical compute file.

- α′(G) = α(L(G)). A matching of two edges is an independent set of size 2 in the line graph.
- χ′(G) = χ(L(G)) ≥ Δ(G). A star with three edges has index 3.
- F_k has χ′ = 3k, Δ = 2k, and μ = k. F_1 is a triangle, with index 3 and maximum degree 2.
- χ′(K_{2n}) = 2n − 1. K4 has index 3.
- Greedy coloring gives χ′ ≤ 2Δ − 1. Maximum degree 3 gives the bound 5.
- König: a bipartite graph, loops aside and multiple edges allowed, has χ′ = Δ. An even cycle has index 2.
- A k-regular loopless graph has χ′ = k if and only if it is 1-factorable.
- The Petersen graph has χ′ = 4, and every 2-factor is two 5-cycles. The notes exhibit a proper 4-edge-coloring.
- Vizing: a simple graph has χ′ ≤ Δ + 1, and each fan has at most Δ + 1 edges. Maximum degree 3 gives index 3 or 4.
- Bipartite graphs and K_{2n} are Class 1. Odd cycles, K_{2n+1}, and the Petersen graph are Class 2. A 5-cycle has index 3.
- A simple graph with an overfull subgraph is Class 2. K5 has 10 edges and maximum degree 4, and 20 > 16, so K5 is overfull.

## Concepts

- A loop has no proper edge coloring. Parallel edges are adjacent in the line graph.
- An Eulerian circuit of G is a spanning cycle of L(G). The converse is an exercise and is not asked.
- Multiple edges can force more than Δ + 1 colors. F_k needs 3k colors.
- 2 is invertible modulo 2n − 1 because the modulus is odd.
- At most Δ − 1 colors are already used at each end, so at most 2Δ − 2 colors are blocked.
- König's proof regularizes to degree Δ. The two sides then have the same order.
- A perfect matching of a regular bipartite graph peels the degree by 1.
- A perfect matching of the underlying simple graph is a perfect matching of the multigraph after one copy of each chosen edge is kept.
- A 3-edge-coloring of the Petersen graph would leave a 2-factor of even cycles. Every 2-factor is two 5-cycles.
- The five spokes are an edge cut, so a 2-factor uses 0, 2, or 4 of them.
- Each of those three counts produces two 5-cycles, or a vertex of degree 3 in the 2-factor.
- With Δ + 1 colors, every vertex misses a color.
- Along a Vizing fan the colors at the center are distinct and the index increases.
- Shifting the fan colors one step keeps the coloring proper.
- The two-colored path is switched before the fan is shifted.
- Vizing's argument uses a simple graph.
- Each color meets an odd subgraph in a matching of size at most (n(H) − 1)/2.
- K_{2n+1} is overfull, because 2n(2n + 1) > 2n · 2n.

## Identification

Six questions at each difficulty. Keys were recomputed. Labels are the colors.

- The edges of the color that is used once.
- The edges that share a vertex and a color.
- The color class of the edge between the infinity vertex and vertex 0 in the round-robin coloring of K_{2n}.
- The vertex that misses the most colors. It is the gold pendant.
- The unique perfect matching whose deletion leaves two equal components. These are the spokes between two cycles.
- The red and blue edges in the component of the marked vertex. The green edges are a third color.

## Left out

- Shannon's bound χ′ ≤ floor(3Δ/2). The proof uses the multigraph Vizing–Gupta bound, which these notes cite and do not prove.
- The Overfull Conjecture, and Pitfall 26.17 about the threshold 3n/10 versus n/3. The computer check on the Petersen graph minus a vertex is not a question.
- Conjecture 7.1.14 and the Andersen–Goldberg bound.
- The 1-factorization Conjecture, including the 2016 theorem for large order. The notes do not prove it.
- The line-graph characterization in 7.1.15–7.1.18.
- Holyer's theorem that deciding the class is NP-complete. It is cited, not proved.
- Running times of the algorithms. The steps of the algorithms are in the concept questions.
- The count “exactly six 2-factors.” The classification of every 2-factor as two 5-cycles is proved and is included.
- Exercises and the verification appendix.

## Check

Validation passed with Chapters 1–7.

276 question files: 92 definitions, 88 formulas, 72 concept questions, and 24 identification questions. The definition count includes the 44 formula twins. The overfull definition and Proposition 26.15 account for the definition, the formula, and the two overfull concepts above.
