# Section 3.2 inventory

Source: `add_lesson/Chapters/chapter_3/3-23-algorithm-factor(1).pdf`, Lecture 15 (West §3.2).
Stored lessons: `def_3_2_aug` through `thm_3_2_gale`.

Stable matchings are included. The notes omit the starred items 3.2.12–3.2.14 and the faster bipartite-matching subsection. Hopcroft–Karp is cited there and is not a quiz source. Exercises 15.1–15.9 stay on the PDF.

## Used but not proved here

- Real weights, and any Hungarian opening cover other than the row maxima, lie outside the termination argument.
- The O(√n m) algorithm is in the omitted section.

## Definitions

- The augmenting-path search from every unsaturated vertex of X.
- Running time, input size, and the meaning of a polynomial bound.
- Transversal and the assignment problem.
- Excess and the equality subgraph.
- The Hungarian algorithm on rational weights.
- Unstable pair, stable matching, and the Gale–Shapley proposal rule. The men propose.

## Formulas

- Gale–Shapley stops after at most n^2 − n + 1 rounds. For 3 men that bound is 7.
- At most n(n − 1) rejections occur. For 3 men that bound is 6.
- Repeated search from the empty matching runs in O(nm), for a graph with at least one edge. The symbols n and m are the vertex count and the edge count.
- A weighted cover costs at least as much as any perfect matching weighs. Equal numbers, such as weight 9 and cost 9, mean both are optimal.

## Identification

- The vertex common to every minimum vertex cover of a triangle with a pendant edge. Isolated vertices added beside it are not in the cover.
- The bipartite part containing a marked endpoint of a path.
- A vertex missed by every maximum matching. On these graphs that vertex is the isolated vertex beside a clique.
- A cut-edge: the pendant on a cycle, then the bridge between two copies of K_7.

## Concepts

- A returned path is augmenting. A returned set with no path is a cover of the same size as the matching.
- Repeating the search from any matching produces a maximum matching, and the procedure proves König–Egerváry.
- A parent pointer is written once and is never replaced.
- A perfect matching in the equality subgraph is a maximum-weight matching.
- Rational weights make the Hungarian algorithm stop. Each update lowers the cost by a positive integer after the weights are scaled.
- Gale–Shapley returns a stable matching, so every strict preference list has one.
- A man who prefers another woman was rejected by her for someone she ranks higher.
- Proposals move down a man's list, a woman who has been proposed to stays proposed to, and no man is rejected by every woman. West's proof omits that last step. The notes supply it.
- With nonnegative weights, a missing edge may be given weight 0, and some maximum-weight matching is then perfect.

## Check

Validation passed with the rest of the bank.

148 question files: 48 definitions, 32 formulas, 52 concept questions, and 16 identification questions. Real weights and the omitted faster algorithm are marked as outside the proved argument. The exercises have no question files.
