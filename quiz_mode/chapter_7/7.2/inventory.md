# Section 7.2 inventory

Source: `add_lesson/Chapters/chapter_7/7.2-hamiltonian-cycles.pdf` (Lecture 27, West §7.2).

Exercises 7.2.1–7.2.3 and the notes' own exercises A–D are not quiz sources. Graphs in this section are simple: loops and extra copies of an edge do not affect Hamiltonicity.

## Definitions

- Hamiltonian cycle, and Hamiltonian graph.
- Hamiltonian path.
- Hamiltonian closure C(G).
- Closed graph: C(G) = G.
- Chvátal's condition on the nondecreasing degree sequence.
- Termwise domination of degree sequences.
- The extremal graph G_{n,i} = (K_i + K_{n−2i}) ∨ K_i.
- Hamiltonicity depends only on the underlying simple graph.

## Formulas

Each formula also has a definition twin and a numerical compute file.

- A Hamiltonian graph on at least 3 vertices is 2-connected. A Hamiltonian bipartite graph has equal parts. Parts of sizes 2 and 3 give no spanning cycle. The sufficiency of equal parts for K_{m,n} is not asked.
- If G is Hamiltonian and S is a nonempty vertex set, then G − S has at most |S| components. Deleting one vertex of a cycle leaves one path.
- The balanced bipartite graph on 10 + 10 vertices in the notes fails the condition at {a, b}, which leaves three components. The Petersen graph meets the condition and is not Hamiltonian.
- Two cliques sharing a vertex realize minimum degree floor((n − 1)/2) and are not Hamiltonian. For odd n, K_{(n−1)/2,(n+1)/2} is another example.
- Dirac: δ ≥ n/2 and n ≥ 3 imply Hamiltonian. K3 has minimum degree 2, which is at least 3/2.
- Ore: if u and v are nonadjacent and d(u) + d(v) ≥ n, then G is Hamiltonian if and only if G + uv is. The index sets S and T meet. On 4 vertices, two nonadjacent vertices of degree 2 have degree sum 4.
- Bondy–Chvátal: G is Hamiltonian if and only if C(G) is. The closure of a 4-cycle is K4.
- Chvátal's condition implies Hamiltonian for n ≥ 3. K3 has degrees 2, 2, 2, and the first degree exceeds 1.
- If the condition fails at i, the termwise largest such sequence is realized by G_{n,i}. Deleting the i universal vertices leaves i + 1 components. For n = 5 and i = 1, that number is 2.
- For n ≥ 2, G has a Hamiltonian path if and only if G ∨ K1 is Hamiltonian. One edge, joined to a new vertex at both ends, becomes a triangle.
- The path degree condition: for i < (n + 1)/2, d_i ≥ i or d_{n+1−i} ≥ n − i. A path on 3 vertices has a Hamiltonian path, and the join is a fan on 4 vertices.
- Chvátal–Erdős: if κ(G) ≥ α(G) and G is not K2, then G is Hamiltonian. K3 has connectivity 2 and independence number 1.

## Concepts

- Deleting S from a Hamiltonian cycle leaves at most |S| remaining paths, one in each component of G − S.
- Three degree-2 vertices can force six edges into every Hamiltonian cycle, with three of them at one vertex. The component condition is not sufficient.
- A Hamiltonian cycle of the Petersen graph would be a 10-cycle. Every 2-factor is two 5-cycles.
- Dirac follows from Ore by edging up a counterexample until some nonadjacent pair has degree sum at least n.
- K2 shows that Dirac's theorem needs n ≥ 3.
- The crossover cycle drops the path edge between an index in S ∩ T and the next vertex.
- Ore's lemma needs n ≥ 4, because the two degrees are at most n − 2 and already sum to at least n.
- The closure does not depend on the order of the added edges.
- If the closure is complete, deleting the added edges in reverse and applying the crossover yields a Hamiltonian cycle of G.
- Adding edges preserves Chvátal's condition, because the sorted degrees do not fall.
- A closed graph other than K_n fails the condition. If the minimum degree is 0, the failure is at i = 1. The condition does not speak about i = 0.
- The sequence 2, 2, 2, 2, 2 fails the condition, but its only realization is C5. The proved reading is monotone: the condition holds exactly when every graph with a larger sorted degree sequence is Hamiltonian.
- In the path theorem every old degree increases by 1 and the new vertex has degree n.
- No successor of a neighbor of a missed component is adjacent to that component.
- Those successors are pairwise nonadjacent, and with a vertex of the component they exceed α(G).
- The extension algorithm returns a Hamiltonian cycle or a separating set U with an independent set of size |U| + 1.

## Identification

Six questions at each difficulty. Keys were recomputed.

- The unique minimal vertex set S with more components in G − S than |S|. It is the shared vertex of two cliques.
- The edges incident to a degree-2 vertex. On K_n with an ear, those are the two ear edges; on the triangle the third vertex also has degree 2.
- The unique nonadjacent pair in K_n minus one edge. Their degrees sum to at least n.
- The chord of a cycle. It lies on no Hamiltonian cycle; the cycle itself is the only one.
- The edges the closure adds. The built edges are the original graph. For a 4-cycle they are the two diagonals; for K_n minus an edge they are that edge.
- The unique minimum-degree vertex of G_{n,1}. It is the degree-1 vertex outside the joined clique.

## Left out

- Toughness, Remark 7.2.6, Chvátal's toughness conjecture, and the Bauer–Broersma–Veldman examples. The toughness of the Petersen graph is a computer check in the notes.
- “K_{m,n} is Hamiltonian if m = n ≥ 2.” The notes prove that a Hamiltonian bipartite graph has equal parts. They do not prove the converse.
- Directed cycles, 7.2.21–7.2.22.
- Jackson's theorem, Tutte's conjecture and Horton's counterexample, and Dirac's circumference bound. Remark 7.2.18 and 7.2.20 report them and do not prove them.
- The count of 10 degree sequences of length at most 7 that fail the condition but are Hamiltonian. The single sequence 2, 2, 2, 2, 2 is in the notes and is included.
- Exercises and the verification appendix.

## Check

Validation passed with Chapters 1–7.

264 question files: 80 definitions, 96 formulas, 64 concept questions, and 24 identification questions. The definition count includes the 48 formula twins.
